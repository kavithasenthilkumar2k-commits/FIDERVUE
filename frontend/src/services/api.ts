import type {Role} from '../types'
export async function call<T>(role:Role,customerId:string,path:string,body?:unknown,method?:string):Promise<T>{
 const response=await fetch('/api'+path,{method:method||(body===undefined?'GET':'POST'),headers:{'Content-Type':'application/json','X-Demo-Role':role,'X-Demo-Customer':customerId},body:body===undefined?undefined:JSON.stringify(body)})
 let result:any
 try{result=await response.json()}catch{throw new Error('The local server did not return data. Check that FIDERVUE is running.')}
 if(!response.ok){let detail=result.detail
  if(Array.isArray(detail))detail=detail.map((x:any)=>x.msg).join('; ')
  throw new Error(typeof detail==='string'?detail:'Request could not be completed.')
 }
 return result as T
}
