# Content editing

The first CMS forms cover **News & events**, **Digital archives & collections**, **Datasets**, and **Board**. These forms write the canonical JSON sources used by the static generator. Historical news, original archive descriptions, About and Contacts have not yet been migrated into forms. They remain preserved in `content/imported/`.

## Editors

1. Open the published site's `/admin/` address.
2. Choose **Login with GitHub** using your own account. A repository administrator must first grant that account write access to `ul-dhc/traditionarchives.org`.
3. Choose a collection and expand an entry or add one to its list. Image fields support uploads.
4. Save a draft, mark it ready for review, then publish. This uses Decap's editorial workflow and GitHub branches/pull requests.
5. Publishing merges the content change into `main`. GitHub Actions validates and deploys the site. Check the Actions result before assuming a change is live.

This workflow does not itself enforce separate author/publisher roles. Repository permissions and branch protection are administered in GitHub. Do not share a GitHub login.

Dates above news titles are publication dates; leave the publication date blank when unknown. Event dates belong in **Event date and location**. Keep stable IDs unchanged after publication. The first four news items marked for homepage inclusion appear there. Board Co-Chairs are grouped by their role; other members should be kept in surname order.

Resource descriptions are plain text with the existing simple `**bold**` and `*italic*` support, not full Markdown. News paragraphs are plain text. Extra imported metadata is preserved by hidden fields. Image captions and alternative text should be supplied for uploads.

## Current connection status

`public/admin/settings.json` contains the public OAuth service URL. Until `auth_url` is set, the deployed editor displays a setup message and cannot sign in. No passwords, tokens or client secrets belong in this file or anywhere in the repository.

Localhost always uses Decap's in-memory `test-repo` backend. It cannot change local files or the GitHub repository, and it does not display existing records. Reloading discards demo changes.

```sh
python3 build.py
python3 -m http.server 4186 --bind 127.0.0.1 --directory outputs/traditionarchives-site
# http://127.0.0.1:4186/admin/
```

## Cloudflare connection (one-time administrator setup)

The site stays on GitHub Pages. Only the OAuth exchange runs in Cloudflare Workers.

1. Create a Worker named `traditionarchives-cms-auth` using `cms/cloudflare/worker.mjs`. `wrangler.jsonc` is provided for CLI deployment; GitHub publication continues through GitHub Desktop.
2. Register a GitHub OAuth App with the site's homepage and the exact callback `https://<worker-host>/callback`.
3. Set `GITHUB_CLIENT_ID` as a public Worker variable and `GITHUB_CLIENT_SECRET` as an encrypted Worker secret. Set the non-secret `CMS_ORIGIN` to `https://dhc.lu.lv`. Enter secrets directly into Cloudflare; never commit them or paste them into chat.
4. Set `public/admin/settings.json` → `auth_url` to `https://<worker-host>` (without a trailing slash), then publish the site through GitHub Desktop.
5. `/health` confirms configuration presence, without returning credentials. Test sign-in using an account with repository write access. Verify a draft and published content update end to end.

The GitHub OAuth App requests `public_repo`, which covers the signing-in user's public repositories, not just this repository. This limitation must be disclosed before authorization. The Worker additionally checks write access to this specific repository before passing a token to the editor. It never saves or logs tokens, uses PKCE and a secure state cookie, and only sends the result to the configured CMS origin. Decap holds the editor session in the browser; sign out on shared devices.

The Worker does not implement token refresh. If a GitHub session expires, sign out and sign in again. Cloudflare invocation logs are disabled to avoid retaining OAuth callback addresses. Application error logging remains available. Do not log OAuth tokens, request payloads or callback URLs.

If the public domain changes later, update the CMS origin and OAuth App homepage/callback settings as appropriate. Uploaded content uses domain-independent `/assets/images/...` paths; the deployment packager adds the GitHub Pages project prefix.

## Validation

```sh
python3 build.py
python3 tests/check_site.py
python3 -m unittest discover -s tests -p 'test_*.py'
node --test cms/cloudflare/worker.test.mjs
python3 prepare_pages.py --base-path /traditionarchives.org/
```

The historical HTML snapshot is intentionally optional after CMS introduction: genuine editorial changes must be publishable. To verify an infrastructure-only change against the original unchanged copy and design, run `python3 tests/output_snapshot.py outputs/traditionarchives-site` or set `TRADARCH_ASSERT_BASELINE=1` for the Python tests. The original fixture remains unchanged. The new `/admin/` application is excluded from that historical snapshot; site URL validation still includes it.

## Provisioned authentication

Worker: `https://traditionarchives-cms-auth.odd-band-83ae.workers.dev`.
The `/health` endpoint confirms configuration presence. `CMS_ORIGIN` is
`https://dhc.lu.lv`. Invocation logs are disabled. The OAuth App is
**Tradition Archives CMS**, owned by `sanitareins` (GitHub app ID `4125630`).
The client ID is a public Worker variable. The client secret is stored only as
an encrypted Cloudflare secret, and is never part of the repository.
The exact callback is `https://traditionarchives-cms-auth.odd-band-83ae.workers.dev/callback`.

The `ul-dhc` organization approved this OAuth App using its owner account.
Personal account `sanitareins` was verified through a successful sign-in,
loading the real content, saving a draft and creating the corresponding
GitHub editorial pull request. The temporary test draft was closed without
merging and its branch removed. No test item was published.

Each editor must authorize the OAuth App at first sign-in and have repository
write access. Publishing a real editorial change still triggers the existing
GitHub Pages validation/deployment workflow.
