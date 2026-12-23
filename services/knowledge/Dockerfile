# outlinewiki/outline:1.14.1 (multi-arch index). 1.14.0+ fixes CVE-2026-158807 / GHSA-c38r-4mp7-vj9v.
FROM outlinewiki/outline@sha256:72281a2664d5128729f28c649595a3f32e3910db272b5c97da3389e759958c87
COPY --chown=1001:1001 roles.cjs /opt/outline/build/server/blak/roles.cjs
COPY --chown=1001:1001 enroll.cjs /opt/outline/build/server/blak/enroll.cjs
COPY --chown=1001:1001 patch.cjs roles.test.cjs native.test.cjs /tmp/blak-knowledge/
RUN node /tmp/blak-knowledge/patch.cjs \
    && cp /opt/outline/build/server/blak/roles.cjs /tmp/blak-knowledge/roles.cjs \
    && node --check /opt/outline/build/server/routes/api/users/users.js \
    && node --test /tmp/blak-knowledge/roles.test.cjs /tmp/blak-knowledge/native.test.cjs \
    && rm -r /tmp/blak-knowledge
