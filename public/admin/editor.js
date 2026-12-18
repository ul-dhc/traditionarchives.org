/* Explicit initialization prevents a localhost preview from writing to the live repository. */
(async function () {
  const status = document.getElementById('cms-status');
  try {
    const [configResponse, settingsResponse] = await Promise.all([fetch('./config.yml'), fetch('./settings.json')]);
    if (!configResponse.ok || !settingsResponse.ok) throw new Error('Editor configuration could not be loaded.');
    const config = await configResponse.json(), settings = await settingsResponse.json();
    const local = ['localhost', '127.0.0.1', '[::1]'].includes(location.hostname);
    if (local) {
      config.backend = {name: 'test-repo'};
      config.publish_mode = 'simple';
      status.textContent = 'Local demonstration. Changes are temporary and do not reach GitHub.';
      document.title = 'Local demo · Tradition Archives editor';
    } else {
      if (!settings.auth_url || !settings.auth_url.startsWith('https://')) {
        status.textContent = 'GitHub sign-in is being configured. The editor is not connected yet.';
        return;
      }
      config.backend.base_url = settings.auth_url;
    }
    if (!window.CMS) throw new Error('The editor could not be downloaded. Check your connection and reload.');
    const site = new URL('../', location.href);
    config.site_url = config.display_url = site.href;
    CMS.init({config});
    document.getElementById('cms-start').hidden = true;
  } catch (error) {
    status.textContent = error.message || 'The editor could not start. Please reload.';
  }
}());
