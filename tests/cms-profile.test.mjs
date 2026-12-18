import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';
const source = readFileSync(new URL('../public/admin/github-profile.js', import.meta.url), 'utf8');
for (const name of [undefined, null, '', '   ', 'Unknown', 'Sanita Reinsone']) {
  test(`GitHub profile menu uses login when display name is ${JSON.stringify(name)}`, async () => {
    const original = {name, login: 'sanitareins', email: null};
    const credentials = {token: 'test-token'};
    class GitHub {
      async currentUser(received) {
        assert.equal(received, credentials);
        assert.equal(this.marker, 'backend-instance');
        return original;
      }
    }
    const CMS = {getBackend: backend => {
      assert.equal(backend, 'github');
      return {BackendClass: GitHub};
    }};
    runInNewContext(source, {window: {CMS}});
    const backend = new GitHub(); backend.marker = 'backend-instance';
    const result = await backend.currentUser(credentials);
    assert.equal(result.name, name === 'Sanita Reinsone' ? name : 'sanitareins');
    assert.equal(result.login, original.login);
    assert.equal(result.email, original.email);
    assert.equal(original.name, name, 'Do not mutate Decap cached profile data');
  });
}
test('Local demo can initialize without a GitHub backend', () => {
  runInNewContext(source, {window: {CMS: {getBackend: () => undefined}}});
});
