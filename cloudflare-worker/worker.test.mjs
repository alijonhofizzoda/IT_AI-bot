import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { DatabaseSync } from 'node:sqlite';
import { randomBytes } from 'node:crypto';
import worker, { keyHash, validatePayload, reserve, release } from './worker.mjs';

function mockD1() {
    const sql = new DatabaseSync(':memory:');
    sql.exec(readFileSync(new URL('./schema.sql', import.meta.url), 'utf8'));
    return {
        sql,
        prepare(query) {
            return {
                bind(...args) {
                    return {
                        async first() { return sql.prepare(query).get(...args) ?? null; },
                        async run() {
                            const meta = sql.prepare(query).run(...args);
                            return { success: true, meta };
                        }
                    };
                }
            };
        },
        async batch(statements) {
            sql.exec('BEGIN');
            try {
                const results = [];
                for (const statement of statements) results.push(await statement.run());
                sql.exec('COMMIT');
                return results;
            } catch (e) {
                sql.exec('ROLLBACK');
                throw e;
            }
        }
    };
}

async function fixture() {
    const DB = mockD1();
    const key = randomBytes(32).toString('base64url');
    const digest = await keyHash(key);
    const other = randomBytes(32).toString('base64url');
    const otherDigest = await keyHash(other);
    for (const hash of [digest, otherDigest]) DB.sql.prepare('INSERT INTO clients(hash) VALUES (?)').run(hash);
    const calls = [];
    const env = { DB, AI: { async run(model, options) {
        calls.push({ model, options });
        return { response: 'answer' };
    }}};
    const send = (payload, token = key) => worker.fetch(new Request('https://example.test/api/chat', {
        method: 'POST', headers: { 'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
    }), env);
    return { DB, key, digest, other, otherDigest, env, calls, send };
}

test('health and method do not contact model', async () => {
    const { env, calls } = await fixture();
    const res = await worker.fetch(new Request('https://example.test/health'), env);
    assert.equal(res.status, 200);
    assert.deepEqual(await res.json(), { status: 'ok' });
    const bad = await worker.fetch(new Request('https://example.test/api/chat'), env);
    assert.equal(bad.status, 405);
    assert.equal(calls.length, 0);
});

test('reject invalid, unknown or revoked key, no inference', async () => {
    const { DB, key, digest, calls, send } = await fixture();
    assert.equal((await send({ action: 'chat', question: 'hi' }, 'x'.repeat(43))).status, 401);
    DB.sql.prepare('UPDATE clients SET active=0 WHERE hash=?').run(digest);
    assert.equal((await send({ action: 'chat', question: 'hi' }, key)).status, 401);
    assert.equal(calls.length, 0);
    const rows = DB.sql.prepare('SELECT hash FROM clients').all();
    assert.ok(!JSON.stringify(rows).includes(key));
});

test('payload limits match chat contract', () => {
    assert.equal(validatePayload({ action: 'chat', question: 'x'.repeat(1001) }), 400);
    assert.equal(validatePayload({ action: 'chat', question: 'hi', history: [{role:'system', content:'bad'}] }), 400);
    const pair = [{role:'user', content:'q'}, {role:'assistant', content:'a'}];
    assert.equal(validatePayload({ action: 'chat', question: 'hi', history: [...pair.flatMap(() => pair), ...pair, ...pair, ...pair, ...pair] }), 400);
    assert.equal(validatePayload({ action: 'fix', code: 'a'.repeat(8001) }), 413);
    assert.equal(validatePayload({ action: 'chat', question: '\uD800' }), 400);
    const history = Array.from({ length: 10 }, (_, i) => ({ role: i % 2 ? 'assistant' : 'user', content: 'қ'.repeat(1000) }));
    assert.equal(validatePayload({ action: 'chat', question: 'hi', history }), 400);
    assert.equal(validatePayload({ action: 'fix', code: 'x', history: pair }), 400);
});

test('bounded request body and validation do not spend inference budget', async () => {
    const { send, calls, DB } = await fixture();
    assert.equal((await send({action:'chat', question:'x'.repeat(25000)})).status, 413);
    assert.equal((await send({action:'chat', question:''})).status, 400);
    assert.equal((await send({action:'fix', code:'a'.repeat(8001)})).status, 413);
    assert.equal(calls.length, 0);
    assert.equal(DB.sql.prepare('SELECT day_count FROM server_gate').get().day_count, 0);
});

test('explain, fix and chat pass only explicit content; separate users have no server history', async () => {
    const { send, other, calls, DB } = await fixture();
    for (const payload of [
        {action:'explain', code:'print(5)', language:'python'},
        {action:'fix', code:'print(4)', question:'change to 5'},
        {action:'chat', question:'current', history:[{role:'user',content:'my private previous'},{role:'assistant',content:'reply'}]}
    ]) {
        const r = await send(payload);
        assert.equal(r.status, 200);
        assert.deepEqual(await r.json(), {answer:'answer'});
        assert.equal(r.headers.get('Cache-Control'), 'no-store');
    }
    assert.equal((await send({action:'chat', question:'only my request'}, other)).status, 200);
    assert.match(JSON.stringify(calls[2].options.messages), /my private previous/);
    assert.doesNotMatch(JSON.stringify(calls[3].options.messages), /my private previous/);
    assert.equal(calls[3].options.max_tokens, 1024);
    assert.doesNotMatch(JSON.stringify(DB.sql.prepare('SELECT * FROM clients').all()), /private previous|only my request/);
});

test('atomic individual limit, global limit, lease isolation, reset next UTC day', async () => {
    const { DB, digest, otherDigest } = await fixture();
    const now = 120;
    let lease = await reserve(DB, digest, now);
    assert.ok(lease);
    assert.equal(await reserve(DB, otherDigest, now), null);
    await release(DB, 'wrong-lease-id');
    assert.equal(await reserve(DB, otherDigest, now), null);
    await release(DB, lease);
    for (let i = 0; i < 4; i++) {
        lease = await reserve(DB, digest, now);
        assert.ok(lease);
        await release(DB, lease);
    }
    assert.equal(await reserve(DB, digest, now), null);
    lease = await reserve(DB, otherDigest, now);
    assert.ok(lease);
    await release(DB, lease);
    assert.equal(await reserve(DB, otherDigest, now), null);
    lease = await reserve(DB, otherDigest, 86400);
    assert.ok(lease);
    await release(DB, lease);
    assert.equal(DB.sql.prepare('SELECT day_count FROM server_gate').get().day_count, 1);
});

test('provider errors give generic status and release busy lease', async () => {
    const { send, env, DB } = await fixture();
    env.AI.run = async () => { throw new Error('private failure text'); };
    const r = await send({action:'chat',question:'hello'});
    assert.equal(r.status, 503);
    assert.doesNotMatch(await r.text(), /private failure text/);
    assert.equal(DB.sql.prepare('SELECT lease_until FROM server_gate').get().lease_until, 0);
    assert.equal(DB.sql.prepare('SELECT day_count FROM server_gate').get().day_count, 1);
});

test('database failure fails closed', async () => {
    const { env, send, calls } = await fixture();
    env.DB.prepare = () => { throw new Error('database contents'); };
    const r = await send({action:'chat',question:'hello'});
    assert.equal(r.status, 503);
    assert.doesNotMatch(await r.text(), /database contents/);
    assert.equal(calls.length, 0);
});

test('provider completion text preserves numeric answers', async () => {
    const { send, env } = await fixture();
    env.AI.run = async () => ({ response: 22, choices: [{ message: { content: '22' } }] });
    const res = await send({ action: 'chat', question: '17 + 5?' });
    assert.equal(res.status, 200);
    assert.deepEqual(await res.json(), { answer: '22' });
});

test('mentor endpoint is off by default and restricted to a dedicated key', async () => {
    const { env, key, digest, other, calls, DB } = await fixture();
    const send = token => worker.fetch(new Request('https://example.test/api/mentor', {
        method:'POST', headers:{Authorization:'Bearer '+token},
        body: JSON.stringify({prompt:'Teacher instruction',text:'2+3?'})
    }), env);
    assert.equal((await send(key)).status,404);
    env.MENTOR_KEY_HASH = digest;
    assert.equal((await send(other)).status,401);
    assert.equal(calls.length,0);
    assert.equal((await send(key)).status,200);
    assert.deepEqual(calls[0].options.messages,[{role:'system',content:'Teacher instruction'},{role:'user',content:'2+3?'}]);
    assert.equal(DB.sql.prepare('SELECT day_count FROM server_gate').get().day_count,1);
});
