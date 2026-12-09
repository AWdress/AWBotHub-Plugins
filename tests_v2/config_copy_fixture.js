// Host services are mocked; only incumbent UI components are imported read-only.
import * as Vue from 'vue'
import { createPluginHostUi } from '@platform/utils/pluginHostUi.js'
import PluginDialogHost from '@platform/components/ui/PluginDialogHost.vue'
import ConfigForm from '@platform/components/ConfigForm.vue'
import '@platform/styles/tokens.css'
import '@platform/styles/liquid-glass.css'
import '@platform/styles/dialogs.css'
const {createApp,h,ref,markRaw,nextTick}=Vue
const clone=value=>JSON.parse(JSON.stringify(value))
const current=ref(null)
let host,hostUi
window.testErrors=[]
window.testCalls=[]
window.testSaved=null
window.testMode='normal'
window.confirm=()=>{throw new Error('Unexpected native confirmation')}
const app=createApp({setup:()=>()=>[current.value&&h(current.value,{pluginId:host.pluginId,host}),h(PluginDialogHost)]})
app.config.errorHandler=error=>window.testErrors.push(String(error.stack||error))
app.mount('#app')
window.mountPlugin=async(name,component='Config',saved={})=>{
  current.value=null;hostUi?.dispose();await nextTick()
  window.testCalls=[];window.testSaved=null
  let disposed=false
  hostUi=createPluginHostUi({pluginId:name+'__test',requireCurrent:()=>{if(disposed)throw new DOMException('取消','AbortError')}})
  const dispose=hostUi.dispose
  hostUi={...hostUi,dispose:()=>{disposed=true;dispose()}}
  host={pluginId:name+'__test',ui:hostUi.ui,confirm:hostUi.confirm,dialog:hostUi.dialog,
    toast:{success(){},error(){},warning(){},info(){}},route:{path:'/',query:{}},navigate:async()=>{},
    async getConfig(){return clone(saved)},
    async saveConfig(value){window.testSaved=clone(value);return {ok:true,values:clone(value)}},
    async revealSecret(){throw new Error('Mock never holds real credentials')},
    async callApi(path,options={}){
      window.testCalls.push({path,method:options.method||'GET',body:options.body})
      const base={ok:true,items:[],rows:[],logs:[],history:[],records:[],recent:[],accounts:[],sites:[],groups:[],
        sessions:[],sources:[],tasks:[],subscriptions:[],data:[],topics:[],messages:[],running:false,defaults:{},schema:{},
        stats:{},status:{},config:{},overview:{},pagination:{page:1,total:0,pages:1},total:0,page:1,message:'离线测试',results:[],files:[],activity:[]}
      if(name==='remote_print'&&path==='/tasks')return {ok:true,tasks:[]}
      if(name==='zhuque_lottery'&&path==='/transform')return {ok:true,get_leaderboard:[],pay_leaderboard:[]}
      return base
    },
  }
  const entry=await import(/* @vite-ignore */ `/plugins_v2/${name}/frontend/dist/assets/remoteEntry.js`)
  entry.init({vue:{[Vue.version]:{get:async()=>()=>Vue,scope:'default'}}})
  const exported=(await entry.get('./'+component))()
  current.value=markRaw(exported.default||exported)
  await nextTick()
}
window.mountSchema=async(name,schema,saved={})=>{
  current.value=null;hostUi?.dispose();await nextTick()
  host={pluginId:name+'__test'}
  window.testSchemaValues=clone(saved)
  current.value=markRaw({setup(){
    const values=ref(clone(saved))
    return ()=>h(ConfigForm,{schema,modelValue:values.value,pluginId:host.pluginId,
      'onUpdate:modelValue':value=>{values.value=value;window.testSchemaValues=clone(value)}})
  }})
  await nextTick()
}
window.unmountPlugin=async()=>{current.value=null;hostUi?.dispose();await nextTick()}
window.fixtureReady=true
