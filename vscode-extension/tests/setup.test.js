const test = require('node:test');
const assert = require('node:assert/strict');
const { checkServer, CLOUD_SERVER } = require('../online');

test('Health uses GET without key, prompt or code', async () => {
    const ok = await checkServer(CLOUD_SERVER, async (url, options) => {
        assert.equal(url, CLOUD_SERVER + '/health');
        assert.equal(options.method, 'GET');
        assert.equal(options.redirect, 'error');
        assert.equal(options.headers, undefined);
        assert.equal(options.body, undefined);
        return { ok: true, json: async () => ({ status: 'ok' }) };
    });
    assert.equal(ok, true);
});

test('Failed health reports unavailable, without sending another request', async () => {
    let calls = 0;
    await assert.rejects(checkServer(CLOUD_SERVER, async () => {
        calls++;
        return { ok: false };
    }), /IT_AI/);
    assert.equal(calls, 1);
});
