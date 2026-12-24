"""Pin a small native authorization patch; preserve upstream source formatting."""
import ast
import hashlib
from pathlib import Path
import sys

file = Path(sys.argv[1])
source = file.read_text()
if hashlib.sha256(file.read_bytes()).hexdigest() != '93d172e4d0fb675ef89a692ed01c746df3917e8a88329efff825a1c3cfc24c81':
    raise SystemExit('Unexpected upstream knowledge router; review the permission patch before upgrading')

# In Open WebUI 0.14.3 a metadata edit (POST /{id}/update) can no longer change
# membership: the model drops KnowledgeForm.access_grants. Shared editors must
# not regain that path, so fail the build if the native model starts applying it.
model = file.parents[1] / 'models' / 'knowledge.py'
model_source = model.read_text()
updates = [node for node in ast.walk(ast.parse(model_source))
           if isinstance(node, ast.AsyncFunctionDef) and node.name == 'update_knowledge_by_id']
if len(updates) != 1:
    raise SystemExit('Missing native knowledge model update')
update = ast.get_source_segment(model_source, updates[0])
if "exclude={'access_grants', 'meta'}" not in update or 'access_grants' in update.replace("exclude={'access_grants', 'meta'}", ''):
    raise SystemExit('Native knowledge metadata update may change access grants; review before upgrading')

tree = ast.parse(source)
functions = {node.name: node for node in tree.body if isinstance(node, ast.AsyncFunctionDef)}
lines = source.splitlines(keepends=True)
edits = []
for name in ['update_knowledge_access_by_id', 'delete_knowledge_by_id']:
    function = functions[name]
    missing = [node for node in function.body if isinstance(node, ast.If) and ast.unparse(node.test) == 'not knowledge']
    if len(missing) != 1:
        raise SystemExit('Missing native knowledge lookup guard')
    index = missing[0].end_lineno
    edits.append((index, index, "\n    # Shared editors cannot change membership or delete the managed workspace.\n    if knowledge.user_id != user.id and user.role != 'admin':\n        raise HTTPException(status_code=403, detail='Knowledge administration requires its owner or an app admin')\n"))
for start, end, replacement in sorted(edits, reverse=True):
    lines[start:end] = [replacement]
patched = ''.join(lines)
compile(patched, str(file), 'exec')
file.write_text(patched)
print('Native knowledge ownership and access-management patch applied')
