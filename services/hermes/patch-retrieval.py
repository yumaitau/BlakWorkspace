"""Apply native shared-file authorization to both ingestion mutation APIs."""
import ast
import hashlib
from pathlib import Path
import sys

file = Path(sys.argv[1])
source = file.read_text()
if hashlib.sha256(file.read_bytes()).hexdigest() != 'b2ed29aa208b5480bfa91e759cefcd3fbd58d409eb61d50dc9c7cef2ad9b6a11':
    raise SystemExit('Unexpected upstream retrieval router; review file mutation permissions')
functions = {node.name: node for node in ast.parse(source).body if isinstance(node, ast.AsyncFunctionDef)}
# POST /process/file and every upload path index through index_file. Its native
# owner shortcut skips has_access_to_file, which also enforces revoked write
# grants on shared knowledge, so owners must pass the same check.
function = functions['index_file']
original = ast.get_source_segment(source, function)
old = "if file and file.user_id != user.id and user.role != 'admin':"
if original.count(old) != 1:
    raise SystemExit('Missing native file processing guard')
source = source.replace(original, original.replace(old, "if file and user.role != 'admin':"), 1)
old = "if db_file.user_id != user.id and user.role != 'admin':"
if source.count(old) != 1:
    raise SystemExit('Missing native batch file processing guard')
source = source.replace(old, "if user.role != 'admin' and (db_file.user_id != user.id or not await has_access_to_file(db_file.id, 'write', user, db=db)):")
compile(source, str(file), 'exec')
file.write_text(source)
print('Native ingestion now checks shared file write access')
