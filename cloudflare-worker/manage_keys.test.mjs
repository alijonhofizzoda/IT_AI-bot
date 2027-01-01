import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { manage, checkedPrefix } from './manage_keys.mjs';

test('create requires consent and D1 receives only the hash', async () => {
    let sql = '';
    const visible = [];
    const db = async statement => {sql = statement; return {meta:{changes:1}};};
    await manage('create', null, db, async()=>false, (...args)=>visible.push(args));
    assert.equal(sql,'');
    await manage('create', null, db, async()=>true, (...args)=>visible.push(args));
    const key = visible[1][1];
    assert.match(key,/^[A-Za-z0-9_-]{43}$/);
    assert.ok(!sql.includes(key));
    assert.ok(sql.includes(createHash('sha256').update(key).digest('hex')));
});

test('revoke rejects SQL injection and ambiguous keys', async () => {
    assert.throws(()=>checkedPrefix("abc'; DELETE FROM clients"));
    const hash = 'a'.repeat(64);
    const cmds = [];
    const db = async query=>{cmds.push(query); return {results:[{hash, active:1},{hash:'a'.repeat(63)+'b',active:1}]};};
    await assert.rejects(manage('revoke','a'.repeat(12),db,async()=>true),/unique/);
    assert.equal(cmds.length,1);
});
