// Offline production Config pages and native schema renderer; no account or external requests.
import assert from 'node:assert/strict'
import path from 'node:path'
import { readFile, mkdir } from 'node:fs/promises'
import { existsSync } from 'node:fs'
import { pathToFileURL } from 'node:url'
import http from 'node:http'

const root=path.resolve('.')
const platform=process.env.AWBOTHUB_PLATFORM_FRONTEND||path.resolve(root,'../AWBotNest_v2/frontend')
const { build }=await import(pathToFileURL(path.join(root,'plugins_v2/ai/frontend/node_modules/vite/dist/node/index.js')))
const vue=(await import(pathToFileURL(path.join(root,'plugins_v2/ai/frontend/node_modules/@vitejs/plugin-vue/dist/index.mjs')))).default
const { chromium }=await import(pathToFileURL(path.join(platform,'node_modules/playwright/index.mjs')))
await build({configFile:false,root,base:'/tests_v2/config_copy_dist/',plugins:[vue()],
  resolve:{alias:{vue:path.join(platform,'node_modules/vue/dist/vue.esm-bundler.js'),'@platform':path.join(platform,'src')}},
  build:{outDir:'tests_v2/config_copy_dist',emptyOutDir:true,rollupOptions:{input:path.join(root,'tests_v2/config_copy_fixture.html')}},logLevel:'error'})
const manifest=JSON.parse(await readFile(path.join(root,'manifest_v2.json'),'utf8')).plugins
const server=http.createServer(async(req,res)=>{
  try{
    const url=new URL(req.url,'http://localhost')
    const published=decodeURIComponent(url.pathname).match(/^\/api\/plugins\/([a-z0-9_]+)\/fe\/(.*)$/)
    const assetPath=published?`/plugins_v2/${published[1]}/frontend/dist/${published[2]}`:decodeURIComponent(url.pathname)
    const local=path.resolve(root,'.'+assetPath)
    if(!local.startsWith(root+path.sep))throw new Error('Outside fixture')
    const bytes=await readFile(local)
    res.writeHead(200,{'Content-Type':{'.html':'text/html; charset=utf-8','.js':'application/javascript; charset=utf-8',
      '.css':'text/css; charset=utf-8','.png':'image/png','.svg':'image/svg+xml'}[path.extname(local)]||'application/octet-stream'})
    res.end(bytes)
  }catch{res.writeHead(404);res.end('Not found')}
})
await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve))
const origin=`http://127.0.0.1:${server.address().port}`
const browser=await chromium.launch({headless:true,args:['--no-proxy-server']})
const page=await browser.newPage({viewport:{width:1280,height:960}})
const errors=[],blocked=[]
page.on('pageerror',error=>errors.push(error.message))
page.setDefaultTimeout(10000)
await page.route('**/*',route=>{
  const url=new URL(route.request().url())
  if(url.origin!==origin){blocked.push(url.origin);return route.abort()}
  if(url.pathname.startsWith('/api/')&&!/^\/api\/plugins\/[^/]+\/fe\//.test(url.pathname))return route.fulfill({status:200,contentType:'application/json',body:'{}'})
  return route.continue()
})
const defaults=schema=>Object.fromEntries(Object.entries(schema).filter(([,spec])=>Object.hasOwn(spec,'default')).map(([key,spec])=>[key,spec.default]))
const screenshotDir=path.join(root,'tests_v2/config_copy_screenshots')
const rendered=[]
try{
  await page.goto(origin+'/tests_v2/config_copy_dist/tests_v2/config_copy_fixture.html',{waitUntil:'domcontentloaded'})
  await page.waitForFunction(()=>window.fixtureReady)
  for(const [name,meta] of Object.entries(manifest)){
    const distributed=existsSync(path.join(root,meta.path,'frontend/dist/assets/remoteEntry.js'))
    await page.evaluate(async({name,meta,distributed,defaults})=>{
      window.testMode='normal'
      if(distributed)await window.mountPlugin(name,'Config')
      else await window.mountSchema(name,meta.config_schema||{},defaults)
    },{name,meta,distributed,defaults:defaults(meta.config_schema||{})})
    await page.waitForTimeout(80)
    assert.deepEqual(await page.evaluate(()=>window.testErrors.splice(0)),[],name+' runtime')
    assert.ok((await page.locator('#app').innerText()).trim().length>3,name+' empty page')
    // Every aria-describedby token must still exist after explanatory nodes are removed.
    const dangling=await page.evaluate(()=>[...document.querySelectorAll('[aria-describedby]')].flatMap(el=>
      el.getAttribute('aria-describedby').split(/\s+/).filter(id=>id&&!document.getElementById(id))))
    assert.deepEqual(dangling,[],name+' orphan description reference')
    rendered.push(name)
    console.log('PASS configuration',name,distributed?'distributed Vue':'native schema')
  }
  // Representative existing save paths still submit the same setting keys and values.
  await page.evaluate(()=>window.mountPlugin('ssd_assistant','Config',{lottery_enabled:true,
    lottery_delay_min_seconds:2,lottery_delay_max_seconds:5,ssd_click_mode:'once',confirm_delay_seconds:0.5}))
  await page.getByRole('button',{name:'保存配置',exact:true}).click()
  await page.waitForFunction(()=>window.testSaved!==null)
  assert.deepEqual(await page.evaluate(()=>window.testSaved),{lottery_enabled:true,
    lottery_delay_min_seconds:2,lottery_delay_max_seconds:5,ssd_click_mode:'once',confirm_delay_seconds:0.5})
  // Removing repeated helpers must not break the existing destructive-action confirmation.
  await page.evaluate(()=>window.mountPlugin('remote_print','Config',{print_mode:'agent'}))
  await page.getByRole('button',{name:'生成电脑端连接密钥',exact:true}).click()
  await page.getByRole('dialog').waitFor()
  assert.ok((await page.getByRole('dialog').innerText()).includes('旧密钥'))
  await page.getByRole('dialog').getByRole('button',{name:'取消',exact:true}).click()
  assert.equal(await page.evaluate(()=>window.testCalls.filter(call=>call.method==='POST').length),0)
  const release=manifest.platform_release
  await page.evaluate(({schema,values})=>window.mountSchema('platform_release',schema,values),
    {schema:release.config_schema,values:defaults(release.config_schema)})
  await page.locator('.field').filter({has:page.getByText('检查间隔（分钟）',{exact:true})}).locator('input[type=number]').fill('20')
  assert.equal(await page.evaluate(()=>window.testSchemaValues.check_interval),20)
  assert.equal(await page.getByText('旧版 AI 接口（已停用）',{exact:true}).count(),0)
  assert.equal(await page.getByText('旧版 AI 密钥（已停用）',{exact:true}).count(),0)
  // One batched visual inspection across desktop/mobile and incumbent token themes.
  await mkdir(screenshotDir,{recursive:true})
  for(const name of ['platform_release','ai','remote_print','pt_multi_checkin','ssd_assistant']){
    const meta=manifest[name]
    if(name==='platform_release')await page.evaluate(({schema,values})=>window.mountSchema('platform_release',schema,values),{schema:meta.config_schema,values:defaults(meta.config_schema)})
    else await page.evaluate(name=>window.mountPlugin(name,'Config'),name)
    await page.waitForTimeout(80)
    for(const [theme,width] of [['light',1280],['dark',390],['transparent',390]]){
      await page.setViewportSize({width,height:900})
      await page.evaluate(theme=>{
        const root=document.documentElement
        root.removeAttribute('style');root.dataset.theme=theme
        if(theme==='light')for(const [key,value] of Object.entries({'bg-canvas':'#f4f6fa','bg-base':'#f4f6fa',
          'bg-card':'#fff','bg-elevated':'#fff','surface-inset':'#edf0f5','text-primary':'#1c1c1e',
          'text-secondary':'#4e5563','text-muted':'#636b78','border':'#cbd1db','border-card':'#cbd1db',
          'border-light':'#b9c2ce','accent-solid':'#215bd6'}))root.style.setProperty('--'+key,value)
      },theme)
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+2),false,name+' '+theme+' horizontal overflow')
      await page.screenshot({path:path.join(screenshotDir,`${name}-${theme}.png`),fullPage:true})
    }
  }
  assert.deepEqual(errors,[],'uncaught browser errors')
  assert.deepEqual(blocked,[],'external requests must never occur')
  console.log(`PASS ${rendered.length} configuration pages; field/save/hidden migrations/danger cancellation; 15 desktop/mobile/theme captures`)
}finally{
  if(errors.length)console.error(errors)
  await page.evaluate(()=>window.unmountPlugin()).catch(()=>{})
  await browser.close();await new Promise(resolve=>server.close(resolve))
}
