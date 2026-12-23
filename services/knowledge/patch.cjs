'use strict';
const { readFileSync, writeFileSync } = require('node:fs');
const { createHash } = require('node:crypto');
const { join } = require('node:path');
const root = process.argv[2] || '/opt/outline/build/server';
function patch(path, digest, edits) {
  const file = join(root, path);
  let source = readFileSync(file, 'utf8');
  if (createHash('sha256').update(source).digest('hex') !== digest) throw Error('Unexpected upstream Outline file: ' + path);
  for (const [before, after, count = 1] of edits) {
    if (source.split(before).length !== count + 1) throw Error('Ambiguous native Knowledge patch: ' + path);
    source = source.replaceAll(before, after);
  }
  writeFileSync(file, source);
}
patch('policies/cancan.js', '44044e0eafcbfe2ddd0ec4d225f5fc49b50341c5f5214211d4164f167de6d769', [
  ['this.computeCan = (performer, action, target, options)=>{', 'this.computeCan = (performer, action, target, options)=>{\n            if (!require("../blak/roles.cjs").allows(performer, action, target)) return false;'],
]);
patch('policies/user.js', 'b9618bb5fa6da68530fd73430f538b5a45cfc84b4012d8a3a53b6b37659099ed', [
  ['!user?.isSuspended, user?.id !== actor.id', '(!user?.isSuspended || actor.id === process.env.BLAK_ROLE_CONTROLLER_ID), user?.id !== actor.id', 2],
]);
patch('models/User.js', 'c8a7665eda23f3ed7f913cd5c0b4bc70fc7e8fe45657ff27e455414bb8b75aaf', [
  ['static async updateMembershipPermissions(model, options) {', `static async updateMembershipPermissions(model, options) {
        // The native policy cap enforces viewer access without destroying the
        // pre-existing collection ACLs needed when Blak ID restores a writer.
        if (process.env.BLAK_ROLE_CONTROLLER_ID && model.role === _types.UserRole.Viewer) return;`],
]);
patch('routes/api/users/users.js', '9c7c4b51061905d9db308f1a92b75936da73b817e570ecac914d08761762faf6', [
  ['const router = new _router.default();', `const router = new _router.default();
router.post("users.blak_identities", (0, _authentication.default)({ role: _types.UserRole.Admin }),
  async ctx => require("../../../blak/roles.cjs").identities(ctx, _models));`],
]);
patch('commands/userProvisioner.js', '746a9456f386aa14af2634f443c0453a0bea09089e0c732d76c7be479291b37e', [
  ['providerId: String(authentication.providerId)', 'providerId: String(authentication.providerId),\n            authenticationProviderId: authentication.authenticationProviderId'],
  ['    if (existingUser) {', `    if (existingUser && process.env.BLAK_ROLE_CONTROLLER_ID) {
        throw (0, _errors.InvalidAuthenticationError)("Blak ID requires an immutable identity link; email cannot link an account");
    }
    if (existingUser) {`],
  ['role: role ?? team?.defaultUserRole,', 'role: process.env.BLAK_ROLE_CONTROLLER_ID ? require("../../shared/types").UserRole.Viewer : (role ?? team?.defaultUserRole),'],
]);
console.log('Native Knowledge identity binding and role limits installed');
