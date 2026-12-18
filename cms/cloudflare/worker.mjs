/** GitHub OAuth bridge for Decap. No tokens or secrets are persisted or logged. */
const cookieName = '__Host-tradarch-oauth';
const headers = {'Cache-Control':'no-store','Referrer-Policy':'no-referrer','X-Content-Type-Options':'nosniff'};
const clearCookie = `${cookieName}=; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=0`;
const json = value => JSON.stringify(value).replace(/</g,'\\u003c');
const random = () => Array.from(crypto.getRandomValues(new Uint8Array(32)), x=>x.toString(16).padStart(2,'0')).join('');
function error(message,status=400) {return new Response(message,{status,headers});}
function popup(origin, result, status) {
 const nonce=random();
 const message=`authorization:github:${status}:${JSON.stringify(result)}`;
 return new Response(`<!doctype html><html lang="en"><meta charset="utf-8"><title>Tradition Archives sign-in</title><p>Completing sign-in. You can close this window after the editor opens.</p><script nonce="${nonce}">
 const origin=${json(origin)}, message=${json(message)};
 if(window.opener){
  const listener=event=>{if(event.origin!==origin||event.source!==window.opener||event.data!=='authorizing:github')return;window.removeEventListener('message',listener);window.opener.postMessage(message,origin);window.close();};
  window.addEventListener('message',listener);window.opener.postMessage('authorizing:github',origin);
 }
 </script></html>`,{headers:{...headers,'Content-Type':'text/html; charset=utf-8','Set-Cookie':clearCookie,'Content-Security-Policy':`default-src 'none'; script-src 'nonce-${nonce}'; frame-ancestors 'none'; base-uri 'none'`}});
}
export async function handle(request, env, fetcher=fetch) {
 const url=new URL(request.url);
 if(request.method!=='GET')return error('Method not allowed',405);
 if(url.pathname==='/health')return new Response(JSON.stringify({service:'traditionarchives-cms-auth',configured:Boolean(env.GITHUB_CLIENT_ID&&env.GITHUB_CLIENT_SECRET&&env.CMS_ORIGIN)}),{headers:{...headers,'Content-Type':'application/json'}});
 if(!['/auth','/callback'].includes(url.pathname))return error('Not found',404);
 if(!env.GITHUB_CLIENT_ID||!env.GITHUB_CLIENT_SECRET||!env.CMS_ORIGIN)return error('CMS authentication has not been configured.',503);
 let origin;
 try {origin=new URL(env.CMS_ORIGIN).origin;if(origin!==env.CMS_ORIGIN||!origin.startsWith('https://'))throw Error();}catch{return error('Invalid CMS origin configuration.',503);}
 const redirectUri=url.origin+'/callback';
 if(url.pathname==='/auth'){
  if(url.searchParams.get('provider')!=='github')return error('Unsupported provider.');
  const state=random(),verifier=random();
  const hash=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(verifier));
  const challenge=btoa(String.fromCharCode(...new Uint8Array(hash))).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');
  const target=new URL('https://github.com/login/oauth/authorize');
  target.search=new URLSearchParams({client_id:env.GITHUB_CLIENT_ID,redirect_uri:redirectUri,scope:'public_repo',state,code_challenge:challenge,code_challenge_method:'S256'}).toString();
  return new Response(null,{status:302,headers:{...headers,Location:target.href,'Set-Cookie':`${cookieName}=${state}.${verifier}; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=600`}});
 }
 const cookie=request.headers.get('Cookie')?.split(';').map(x=>x.trim()).find(x=>x.startsWith(cookieName+'='))?.slice(cookieName.length+1);
 const [state,verifier]=cookie?.split('.')||[];
 if(!state||!verifier||state!==url.searchParams.get('state'))return error('Sign-in expired or invalid. Please start again from the editor.');
 if(url.searchParams.has('error'))return popup(origin,{message:'GitHub sign-in was cancelled.'},'error');
 const code=url.searchParams.get('code');if(!code)return error('Missing authorization code.');
 try {
  const exchange=await fetcher('https://github.com/login/oauth/access_token',{method:'POST',headers:{Accept:'application/json','Content-Type':'application/json'},body:JSON.stringify({client_id:env.GITHUB_CLIENT_ID,client_secret:env.GITHUB_CLIENT_SECRET,code,redirect_uri:redirectUri,code_verifier:verifier})});
  const data=await exchange.json();
  if(!exchange.ok||!data.access_token)return popup(origin,{message:'GitHub could not complete sign-in. Please try again.'},'error');
  // Public visibility does not grant editing. Verify actual push rights before handing the token to Decap.
  const access=await fetcher('https://api.github.com/repos/ul-dhc/traditionarchives.org',{headers:{Accept:'application/vnd.github+json',Authorization:`Bearer ${data.access_token}`,'User-Agent':'TraditionArchives-CMS'}});
  const repo=await access.json();
  if(!access.ok||!repo.permissions?.push)return popup(origin,{message:'Your GitHub account needs write access to ul-dhc/traditionarchives.org. Ask a site administrator for access.'},'error');
  return popup(origin,{token:data.access_token,provider:'github'},'success');
 } catch {return popup(origin,{message:'Sign-in is temporarily unavailable. Please try again.'},'error');}
}
export default {fetch(request, env) {return handle(request, env);}};
