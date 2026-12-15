import assert from 'node:assert/strict';
import { createPublicKey, verify } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { relative } from 'node:path';
import { fileURLToPath } from 'node:url';

const repoRoot = fileURLToPath(new URL('..', import.meta.url));
const hpkeFixture = new URL('./fixtures/hpke-x25519-chacha20.json', import.meta.url);
const signatureFixture = new URL('./fixtures/hpke-base-sender-signature.json', import.meta.url);

// Name the fixture when its JSON is malformed: the parser's position alone doesn't say which file.
function readJson(url) {
  const text = readFileSync(url, 'utf8');
  try {
    return JSON.parse(text);
  } catch (error) {
    const file = relative(repoRoot, fileURLToPath(url)).replaceAll('\\', '/');
    throw new SyntaxError(`${file}: ${error.message}`, { cause: error });
  }
}

const { base, auth } = readJson(hpkeFixture);
const { publicKey, signature } = readJson(signatureFixture);

function hex(value, pattern) {
  assert.match(value, pattern);
  return Buffer.from(value, 'hex');
}

const trustedSender = createPublicKey({
  format: 'jwk',
  key: { kty: 'OKP', crv: 'Ed25519', x: hex(publicKey, /^[0-9a-f]{64}$/).toString('base64url') },
});
const detachedSignature = hex(signature, /^[0-9a-f]{128}$/);
const context = Buffer.from('sotto synthetic HPKE Base signature v1', 'utf8');
const encapsulation = hex(base.enc, /^[0-9a-f]{64}$/);
const ciphertext = hex(base.ct, /^(?:[0-9a-f]{2})+$/);
const otherEncapsulation = hex(auth.enc, /^[0-9a-f]{64}$/);
const otherCiphertext = hex(auth.ct, /^(?:[0-9a-f]{2})+$/);

function verifies(enc, ct) {
  return verify(null, Buffer.concat([context, enc, ct]), trustedSender, detachedSignature);
}

assert.equal(verifies(encapsulation, ciphertext), true, 'the Base vector signature must verify');
assert.equal(verifies(otherEncapsulation, ciphertext), false, 'a substituted encapsulation must fail');
assert.equal(verifies(encapsulation, otherCiphertext), false, 'a substituted ciphertext must fail');
console.log('Verified the detached sender signature and rejected both field substitutions.');
