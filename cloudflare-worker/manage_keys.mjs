// Private administrator tool. Never sends raw keys to D1.
import { randomBytes, createHash } from 'node:crypto';
import { spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createInterface } from 'node:readline/promises';
import { stdin, stdout } from 'node:process';

const root = dirname(fileURLToPath(import.meta.url));
export function generateKey() {
    const key = randomBytes(32).toString('base64url');
    return { key, hash: createHash('sha256').update(key).digest('hex') };
}

export function checkedPrefix(value) {
    if (!/^[a-f0-9]{12,64}$/.test(value || '')) throw new Error('Use a 12-64 character hex ID from list.');
    return value;
}

// Use Node directly rather than an interpolated shell command.
function query(sql) {
    if (!existsSync(join(root, 'wrangler.jsonc'))) throw new Error('Local wrangler.jsonc is missing.');
    const npx = join(dirname(process.execPath), 'node_modules', 'npm', 'bin', 'npx-cli.js');
    if (!existsSync(npx)) throw new Error('Could not find npx. Install Node.js with npm.');
    const result = spawnSync(process.execPath, [npx, '--no-install', 'wrangler', 'd1', 'execute', 'DB',
        '--remote', '--json', '--command', sql], {
        cwd: root, encoding: 'utf8', timeout: 60000, windowsHide: true
    });
    if (result.status !== 0) throw new Error('D1 request failed. Check Wrangler login. Do not repeat an uncertain write.');
    const rows = JSON.parse(result.stdout);
    if (!Array.isArray(rows) || !rows[0]?.success) throw new Error('D1 did not confirm the request.');
    return rows[0];
}

export async function manage(action, prefix, db = query, confirm = async () => false, print = console.log) {
    if (action === 'list') {
        const result = await db('SELECT hash, active FROM clients ORDER BY hash');
        for (const row of result.results || []) print(row.hash.slice(0, 12), row.active ? 'active' : 'revoked');
    } else if (action === 'create') {
        if (!await confirm('Create a new individual CLOUD key?')) return;
        const { key, hash } = generateKey();
        const result = await db("INSERT INTO clients(hash) VALUES ('" + hash + "')");
        if (result.meta?.changes !== 1) throw new Error('Insert was not confirmed.');
        print('ID:', hash.slice(0, 12));
        print('Private key (shown once):', key);
    } else if (action === 'revoke') {
        const id = checkedPrefix(prefix);
        const result = await db("SELECT hash, active FROM clients WHERE hash LIKE '" + id + "%'");
        if (result.results?.length !== 1 || !result.results[0].active) throw new Error('No unique active key.');
        const hash = result.results[0].hash;
        checkedPrefix(hash);
        if (!await confirm('Revoke cloud key ' + hash.slice(0,12) + '?')) return;
        const changed = await db("UPDATE clients SET active=0 WHERE hash='" + hash + "' AND active=1");
        if (changed.meta?.changes !== 1) throw new Error('Revoke was not confirmed.');
        print('Revoked.');
    } else {
        print('node cloudflare-worker/manage_keys.mjs list | create | revoke ID');
    }
}

async function main() {
    const rl = createInterface({ input: stdin, output: stdout });
    try {
        await manage(process.argv[2], process.argv[3], query, async question =>
            (await rl.question(question + ' Type yes: ')).trim() === 'yes');
    } catch (error) {
        console.error(error.message);
        process.exitCode = 1;
    } finally { rl.close(); }
}

if (process.argv[1] && fileURLToPath(import.meta.url).toLowerCase() === process.argv[1].toLowerCase()) await main();
