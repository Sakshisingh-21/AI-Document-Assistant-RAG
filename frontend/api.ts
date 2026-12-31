export type Doc = {id:number;filename:string;pages:number;skipped:number;duplicate?:boolean}
export type Ref = {page:number;chunk_id:number;document_id:number;filename:string;text:string}
export type Turn = {question:string;answer:string;citations:Ref[]}
export type Chat = {id:number;title:string}

export function request(url:string, method:'DELETE'):Promise<void>
export function request<T>(url:string, method?:'GET'|'POST'):Promise<T>
export async function request(url:string, method='GET'): Promise<unknown> {
  const res=await fetch('/api/documents'+url,{method,headers:{'x-documind':'1'}})
  if(!res.ok) throw Error((await res.json().catch(()=>({}))).detail || 'Cannot reach the API.')
  return res.status===204 ? undefined : res.json()
}

export function upload(file:File, report:(percent:number)=>void):Promise<Doc>{
  return new Promise((resolve,reject)=>{
    const xhr=new XMLHttpRequest()
    xhr.open('POST','/api/documents?filename='+encodeURIComponent(file.name))
    xhr.setRequestHeader('x-documind','1')
    xhr.responseType='json'
    xhr.upload.onprogress=e=>{if(e.lengthComputable)report(Math.floor(100*e.loaded/e.total))}
    xhr.onload=()=>xhr.status===200 ? resolve(xhr.response) :
      reject(Error(xhr.response?.detail || 'Upload failed. Check file size and API.'))
    xhr.onerror=()=>reject(Error('Connection lost during upload.'))
    xhr.send(file)
  })
}

export async function readAnswer(res:Response, update:(ref:Ref)=>void):Promise<{answer:string;chat_id:number}>{
  if(!res.ok || !res.body) throw Error((await res.json().catch(()=>({}))).detail || 'Chat unavailable.')
  const reader=res.body.pipeThrough(new TextDecoderStream()).getReader()
  let buffer=''
  while(true){
    const {done,value}=await reader.read()
    if(done) throw Error('Answer interrupted. Reload history before retrying.')
    const lines=(buffer+value).split('\n')
    buffer=lines.pop()!
    for(const line of lines){
      const event=JSON.parse(line)
      if(event.error) throw Error(event.error)
      if(event.citation) update(event.citation)
      if(event.done) return event
    }
  }
}
