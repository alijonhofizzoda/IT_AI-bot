// Offline only. The key is displayed once; only the hash can be stored in D1.
import { randomBytes, createHash } from 'node:crypto';

const key = randomBytes(32).toString('base64url');
const hash = createHash('sha256').update(key).digest('hex');
console.log('Private user key (do not share publicly):', key);
console.log('Store only this hash in D1:', hash);
