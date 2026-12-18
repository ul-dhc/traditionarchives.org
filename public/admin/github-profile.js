/* Decap 3.20 substitutes "Unknown" for an empty GitHub display name.
 * Normalize the GitHub profile before both sign-in and session restoration,
 * so the account menu can show the actual login without extra permissions.
 */
(function (CMS) {
  const backend = CMS?.getBackend('github')?.BackendClass;
  if (!backend) return;
  const currentUser = backend.prototype.currentUser;
  backend.prototype.currentUser = async function (credentials) {
    const user = await currentUser.call(this, credentials);
    const name = typeof user.name === 'string' ? user.name.trim() : '';
    return {
      ...user,
      name: name && name !== 'Unknown' ? user.name : user.login || user.name,
    };
  };
}(window.CMS));
