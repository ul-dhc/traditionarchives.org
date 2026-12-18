import {test} from 'node:test';
import assert from 'node:assert/strict';
import {handle} from './worker.mjs';
const env={GITHUB_CLIENT_ID:'test-client',GITHUB_CLIENT_SECRET:'test-secret',CMS_ORIGIN:'https://dhc.lu.lv'};
const base='https://auth.example.test';
async function start(){
 const response=await handle(new Request(base+'/auth?provider=github'),env);
 const target=new URL(response.headers.get('Location'));
 return {response,target,cookie:response.headers.get('Set-Cookie').split(';')[0]};
}
test('OAuth uses unpredictable state, secure cookie and PKCE; ignores requested scopes',async()=>{
 const a=await start(),b=await start();
 assert.equal(a.response.status,302);assert.notEqual(a.target.searchParams.get('state'),b.target.searchParams.get('state'));
 assert.equal(a.target.origin,'https://github.com');assert.equal(a.target.searchParams.get('scope'),'public_repo');
 assert.equal(a.target.searchParams.get('code_challenge_method'),'S256');assert.equal(a.target.searchParams.get('redirect_uri'),base+'/callback');
 assert.match(a.response.headers.get('Set-Cookie'),/HttpOnly; Secure; SameSite=Lax/);
 assert.equal((await handle(new Request(base+'/callback?code=x&state=forged'),env)).status,400);
});
test('Callback returns token only after validating state and repository write access',async()=>{
 const a=await start();const state=a.target.searchParams.get('state');let requests=0;
 const response=await handle(new Request(base+'/callback?code=code&state='+state,{headers:{Cookie:a.cookie}}),env,async(url,options)=>{
  requests++;
  if(url.endsWith('/access_token')){
   const body=JSON.parse(options.body);assert.equal(body.client_secret,'test-secret');assert.equal(body.code_verifier.length,64);
   return Response.json({access_token:'test-token'});
  }
  assert.equal(options.headers.Authorization,'Bearer test-token');return Response.json({permissions:{push:true}});
 });
 const html=await response.text();assert.equal(requests,2);assert.match(html,/authorization:github:success/);assert.match(html,/test-token/);assert.match(html,/event.source!==window.opener/);
 assert.ok(!html.includes('postMessage(message,\'*\')'));assert.ok(!html.includes('test-secret'));
 assert.match(response.headers.get('Content-Security-Policy'),/frame-ancestors 'none'/);assert.match(response.headers.get('Set-Cookie'),/Max-Age=0/);
});
test('Read-only visitor is rejected and token never appears in error response',async()=>{
 const a=await start(),state=a.target.searchParams.get('state');
 const response=await handle(new Request(base+'/callback?code=code&state='+state,{headers:{Cookie:a.cookie}}),env,async url=>Response.json(url.endsWith('/access_token')?{access_token:'secret-test-token'}:{permissions:{push:false}}));
 const html=await response.text();assert.match(html,/authorization:github:error/);assert.ok(!html.includes('secret-test-token'));
});
test('Missing configuration and unsupported methods fail closed',async()=>{
 assert.equal((await handle(new Request(base+'/auth?provider=github'),{})).status,503);
 assert.equal((await handle(new Request(base+'/auth?provider=other'),env)).status,400);
 assert.equal((await handle(new Request(base+'/auth',{method:'POST'}),env)).status,405);
 assert.equal((await handle(new Request(base+'/callback?code=code&state=x',{headers:{Cookie:'__Host-tradarch-oauth=x.y'}}),{...env,CMS_ORIGIN:'https://dhc.lu.lv/evil'})).status,503);
});
