import {useState} from 'react'
import {Check, FolderOpen, MessageSquare, PanelLeftClose, Plus, Search, ShieldCheck, UploadCloud} from 'lucide-react'
import {findDocuments,type SortOrder} from '../actions.ts'
import type {Chat, Doc} from '../api'
import {Badge,Button,IconButton,Skeleton} from './ui'
import {Brand,PDFIcon} from './art'

type DocumentsProps={
  docs: Doc[]; doc?: Doc; busy:string; pick:()=>void; open:(doc:Doc)=>void
}
type Props=DocumentsProps & {
  cid?:number;chats:Chat[];openChat:(id:number)=>void;reset:()=>void
  collapse:()=>void;overview:()=>void
}

function Documents({docs,doc,busy,open}:DocumentsProps){
  if (busy==='Loading library') return <Skeleton className="h-16"/>
  return docs.length? docs.map(d=>
    <Button key={d.id} className="document" aria-pressed={d.id===doc?.id} disabled={!!busy}
      onClick={()=>open(d)} title={d.filename}>
      <PDFIcon/>
      <span className="flex-1 min-w-0">
        <strong className="block truncate">{d.filename}</strong>
        <small>{d.pages} {d.pages===1?'page':'pages'}{d.skipped>0?' · '+d.skipped+' skipped':''}</small>
      </span>
      {d.id===doc?.id&&<span className="checked"><Check/></span>}
    </Button>): <p className="hint">Your PDFs will appear here.</p>
}

export function Library(props:Props){
  const {docs,doc,busy,pick,chats,cid,openChat,reset,collapse,overview}=props
  return <>
    <header className="bar brand-bar"><Brand/>
      <IconButton className="desktop-left ml-auto" label="Collapse library" onClick={collapse}><PanelLeftClose/></IconButton>
    </header>
    <div className="library-scroll scroll flex-1">
      <Button variant="primary" className="upload w-full" disabled={!!busy} onClick={pick}>
        <UploadCloud/>Upload PDFs
      </Button>
      <section>
        <div className="label-row">
          <h2>Documents</h2><Badge>{docs.length}</Badge>
          <Button className="overview-link ml-auto" aria-label="Library overview" onClick={overview}><FolderOpen/>Overview</Button>
        </div>
        <Documents {...props}/>
      </section>
      <section className="history">
        <div className="label-row">
          <h2>Conversations</h2><Badge>{chats.length}</Badge>
          <IconButton className="ml-auto" label="New conversation" disabled={!doc||!!busy} onClick={reset}><Plus/></IconButton>
        </div>
        {busy==='Loading library'||busy==='Opening PDF'?<Skeleton className="h-10"/>:
          !chats.length?<p className="hint">No conversations yet.</p>:
          chats.map(c=><Button className="chat-row" key={c.id} disabled={!!busy} title={c.title}
            aria-current={c.id===cid?'page':undefined} onClick={()=>openChat(c.id)}>
            <MessageSquare/><span className="truncate">{c.title}</span>
          </Button>)}
      </section>
    </div>
    <footer className="privacy"><ShieldCheck/><div><strong>Local workspace</strong><small>Files stay on this device</small></div></footer>
  </>
}

export function Overview(props:DocumentsProps){
  const {docs,pick,busy}=props
  const [query,setQuery]=useState('')
  const [order,setOrder]=useState<SortOrder>('newest')
  const visible=findDocuments(docs,query,order)
  const pages=docs.reduce((total,d)=>total+d.pages,0)
  const skipped=docs.reduce((total,d)=>total+d.skipped,0)
  return <div className="overview scroll">
    <div className="stats">
      <div>Documents<b>{docs.length}</b></div>
      <div>Total pages<b>{pages}</b></div>
      <div>Pages skipped<b>{skipped}</b></div>
    </div>
    {pages>0&&<div className="coverage">
      <label htmlFor="coverage">{pages-skipped} of {pages} pages with readable text</label>
      <progress id="coverage" max={pages} value={pages-skipped}/>
    </div>}
    <Button className="drop" onClick={pick} disabled={!!busy}><UploadCloud/> Drop PDFs here or browse</Button>
    {docs.length>0&&<div className="library-filters">
      <label><Search/><input type="search" aria-label="Search by filename" placeholder="Search filenames"
        value={query} onChange={e=>setQuery(e.target.value)}/></label>
      <select aria-label="Sort documents" value={order} onChange={e=>setOrder(e.target.value as SortOrder)}>
        <option value="newest">Newest first</option>
        <option value="oldest">Oldest first</option>
        <option value="name">Name A–Z</option>
        <option value="pages">Most pages</option>
      </select>
    </div>}
    {docs.length>0&&!visible.length?<p className="hint" role="status">No matching PDFs. Try another filename.</p>:
      <Documents {...props} docs={visible}/>}
  </div>
}
