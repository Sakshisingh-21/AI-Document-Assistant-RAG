import {useState} from 'react'
import {BookOpen, ChevronLeft, ChevronRight, Expand, PanelRightClose, Quote, ScanText, TextQuote} from 'lucide-react'
import type {Doc,Ref} from '../api'
import {Badge,Button,IconButton,Skeleton} from './ui'

type Props={doc?:Doc;page:number;setPage:(n:number)=>void;src:string}

export function Pager({page,doc,setPage}:Props){
  return <nav className="pager" aria-label="PDF pages">
    <IconButton label="Previous page" disabled={page<=1} onClick={()=>setPage(page-1)}><ChevronLeft/></IconButton>
    <span aria-live="polite">Page <b>{page}</b> of {doc?.pages}</span>
    <IconButton label="Next page" disabled={!doc||page>=doc.pages} onClick={()=>setPage(page+1)}><ChevronRight/></IconButton>
  </nav>
}

function Preview({src,page,enlarge}:Props & {enlarge:()=>void}){
  const [state,setState]=useState('loading')
  return <Button className="preview" aria-label={'Enlarge page '+page} onClick={enlarge}>
    {state==='loading'&&<Skeleton className="page-loading"/>}
    {state==='error'? <span className="hint">Couldn’t load page {page}.</span>:
      <img alt={'PDF page '+page} src={src} onLoad={()=>setState('ready')} onError={()=>setState('error')}/>}
    <span className="expand"><Expand/></span>
  </Button>
}

export function Viewer(props:Props & {refs:Ref[];enlarge:()=>void;collapse:()=>void;loading:boolean}){
  const {doc,refs,enlarge,collapse,loading,src,page,setPage}=props
  return <>
    <header className="bar"><BookOpen/><h2>Source viewer</h2>
      <IconButton label="Hide source viewer" className="desktop-right ml-auto" onClick={collapse}><PanelRightClose/></IconButton>
    </header>
    <div className="viewer-scroll scroll">
      <div className="viewer-doc">
        {loading?<Skeleton className="h-6 w-full"/>:doc?<><ScanText/><strong title={doc.filename} className="truncate">{doc.filename}</strong>
          <IconButton label="Open full page" className="ml-auto" onClick={enlarge}><Expand/></IconButton></>:
          <h3>Page preview</h3>}
      </div>
      {loading?<Skeleton className="sheet"/>:doc?<>
        <Preview key={src} {...props}/><Pager {...props}/>
      </>:<div className="sheet placeholder"><ScanText/>Select a PDF to preview its pages.</div>}
      <section className="sources">
        <div className="label-row"><TextQuote/><h2>Sources</h2><Badge>{refs.length}</Badge></div>
        {!refs.length&&<div className="placeholder">
          <span className="quote-icon"><Quote/></span>
          <strong>No citations yet</strong>
          <p>Ask a question to see supporting passages here.</p>
        </div>}
        {refs.map((r,i)=><Button key={i} className="passage" aria-pressed={r.page===page} onClick={()=>setPage(r.page)}>
          <span><b>Page {r.page}</b><small>Chunk {r.chunk_id}</small></span>
          {r.text}
        </Button>)}
      </section>
    </div>
  </>
}
