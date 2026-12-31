import {useEffect, useRef, useState} from 'react'
import {createRoot} from 'react-dom/client'
import {CircleAlert, Ellipsis, FileText, LoaderCircle, Moon, PanelLeftOpen, PanelRightOpen,
  RefreshCw, SquarePen, Sun, Trash2, UploadCloud, X} from 'lucide-react'
import {request, upload, readAnswer, type Doc, type Turn, type Chat, type Ref} from './api.ts'
import {Library,Overview} from './components/Library'
import {Pager,Viewer} from './components/Viewer'
import {Composer,Message,Welcome} from './components/Chat'
import {Button,Dialog,IconButton,Reveal,Skeleton} from './components/ui'
import './style.css'

function App(){
  const [docs,setDocs]=useState<Doc[]>([])
  const [doc,setDoc]=useState<Doc>()
  const [chats,setChats]=useState<Chat[]>([])
  const [cid,setCid]=useState<number>()
  const [turns,setTurns]=useState<Turn[]>([])
  const [draft,setDraft]=useState('')
  const [busy,setBusy]=useState('Loading library')
  const [notice,setNotice]=useState('')
  const [pane,setPane]=useState('')
  const [page,setPage]=useState(1)
  const [refs,setRefs]=useState<Ref[]>([])
  const [zoom,setZoom]=useState(false)
  const file=useRef<HTMLInputElement>(null)
  const feed=useRef<HTMLDivElement>(null)
  const pick=()=>file.current?.click()
  const url='/'+doc?.id
  const src='/api/documents'+url+'/pages/'+page

  async function work(status:string, fn:()=>Promise<void>){
    setBusy(status); setNotice('')
    try{await fn()}catch(e){setNotice(e instanceof Error?e.message:'Please retry.')}
    finally{setBusy('')}
  }
  function reset(){
    setTurns([]);setCid(undefined);setRefs([]);setDraft('');setPage(1);setPane('')
  }
  async function select(d?:Doc){
    reset();setDoc(d);setChats([])
    if(d)setChats(await request<Chat[]>('/'+d.id+'/chats'))
  }
  async function refresh(id?:number){
    const all=await request<Doc[]>('')
    setDocs(all); await select(all.find(d=>d.id===id) || all[0])
  }
  useEffect(()=>{void work('Loading library',()=>refresh())},[])
  useEffect(()=>{if(feed.current)feed.current.scrollTop=feed.current.scrollHeight},[turns])

  function files(list:File[]){
    if(!list.length || busy)return
    void work('Uploading',async()=>{
      const notes:string[]=[]
      let last=doc?.id
      for(const [i,f] of list.entries()){
        const count=(i+1)+'/'+list.length
        setBusy('Uploading '+count)
        try{
          const d=await upload(f,p=>setBusy(p===100?'Indexing '+count:'Uploading '+count+' · '+p+'%'))
          last=d.id
          if(d.duplicate) notes.push(f.name+' already exists as '+d.filename+'.')
        }catch(e){notes.push(f.name+' · '+String(e))}
      }
      await refresh(last);setNotice(notes.join(' '))
    })
  }
  function fill(value:string){
    setDraft(value)
    document.getElementById('question')?.focus()
  }
  function send(summary=false,preset?:string){
    const question=summary?'Summarize this document':preset??draft.trim()
    if(!doc||busy||!question)return
    setPane('');if(!summary&&!preset)setDraft('');setRefs([])
    void work(summary?'Selecting key passages':'Finding evidence',async()=>{
      const citations:Ref[]=[]
      const paint=(answer:string)=>setTurns([...turns,{question,answer,citations:[...citations]}])
      paint('')
      try{
        const res=await fetch('/api/documents'+url+'/ask',{method:'POST',
          headers:{'content-type':'application/json','x-documind':'1'},
          body:JSON.stringify({question,summary,chat_id:cid})})
        const result=await readAnswer(res,r=>{
          citations.push(r);paint(citations.map(c=>c.text).join('\n\n'))
          setRefs([...citations]);if(citations.length===1)setPage(r.page)
        })
        paint(result.answer);setCid(result.chat_id)
      }catch(e){setTurns(turns);setRefs(turns.at(-1)?.citations||[]);if(!summary&&!preset)setDraft(question);throw e}
      setChats(await request<Chat[]>(url+'/chats'))
    })
  }

  const [collapsed,setCollapsed]=useState(false)
  const [hidden,setHidden]=useState(false)
  const [deleting,setDeleting]=useState(false)
  const [drag,setDrag]=useState(false)
  const [dark,setDark]=useState(()=>{
    try{
      const saved=localStorage.getItem('documind-theme')
      if(saved)return saved==='dark'
    }catch{ /* Storage may be unavailable in private windows. */ }
    return matchMedia('(prefers-color-scheme: dark)').matches
  })
  const menu=useRef<HTMLDetailsElement>(null)
  useEffect(()=>{
    document.documentElement.dataset.theme=dark?'dark':'light'
    try{localStorage.setItem('documind-theme',dark?'dark':'light')}catch{ /* Keep this session's choice. */ }
  },[dark])
  useEffect(()=>{
    const close=()=>setPane(current=>current==='overview'?current:'')
    const queries=[matchMedia('(max-width: 1050px)'),matchMedia('(max-width: 760px)')]
    const outside=(e:Event)=>{
      if(menu.current&&!menu.current.contains(e.target as Node))menu.current.open=false
    }
    const escape=(e:KeyboardEvent)=>{
      if(e.key==='Escape'&&menu.current?.open){
        menu.current.open=false
        menu.current.querySelector('summary')?.focus()
      }
    }
    queries.forEach(q=>q.addEventListener('change',close))
    document.addEventListener('pointerdown',outside)
    document.addEventListener('focusin',outside)
    document.addEventListener('keydown',escape)
    return ()=>{
      queries.forEach(q=>q.removeEventListener('change',close))
      document.removeEventListener('pointerdown',outside)
      document.removeEventListener('focusin',outside)
      document.removeEventListener('keydown',escape)
    }
  },[])
  useEffect(()=>{
    if(!notice)return
    const timer=setTimeout(()=>setNotice(''),12000)
    return ()=>clearTimeout(timer)
  },[notice])

  const closePane=()=>setPane('')
  const openChat=(id:number)=>work('Loading conversation',async()=>{
    const list=await request<Turn[]>(url+'/chats/'+id)
    reset();setTurns(list);setCid(id)
    setRefs(list.at(-1)?.citations||[]);setPage(list.at(-1)?.citations[0]?.page||1)
  })
  function showSource(r:Ref,turn:Turn){
    setRefs(turn.citations);setPage(r.page);setHidden(false)
    if(matchMedia('(max-width: 1050px)').matches)setPane('evidence')
  }
  function reindex(){
    if(!doc)return
    if(menu.current)menu.current.open=false
    void work('Reindexing',async()=>{
      await request(url+'/reindex','POST');await refresh(doc.id);setNotice('Index rebuilt.')
    })
  }
  function remove(){
    setDeleting(false)
    void work('Deleting',async()=>{await request(url,'DELETE');await refresh();setNotice('PDF and conversations deleted.')})
  }
  const shared={doc,busy,pick,send}
  const documents={docs,doc,busy,pick,open:(d:Doc)=>work('Opening PDF',()=>select(d))}
  const library=<Library {...documents} chats={chats} cid={cid} openChat={openChat}
    reset={reset} overview={()=>setPane('overview')} collapse={()=>setCollapsed(true)}/>
  const pdf={src,doc,page,setPage}
  const viewer=<Viewer {...pdf} refs={refs} loading={busy==='Loading library'} enlarge={()=>setZoom(true)} collapse={()=>setHidden(true)}/>
  const opening=['Loading library','Loading conversation','Opening PDF'].includes(busy)
  const canDrop=!busy&&!deleting&&!zoom
  return <div className={'workspace'+(collapsed?' collapsed':'')+(hidden?' hide-viewer':'')}
    onDragOver={e=>{
      e.preventDefault()
      if(canDrop&&e.dataTransfer.types.includes('Files'))setDrag(true)
    }}
    onDragLeave={e=>{if(!e.currentTarget.contains(e.relatedTarget as Node|null))setDrag(false)}}
    onDrop={e=>{e.preventDefault();setDrag(false);if(canDrop){closePane();files(Array.from(e.dataTransfer.files))}}}>
    <input hidden multiple type="file" accept=".pdf,application/pdf" ref={file} onChange={e=>{
      const list=Array.from(e.target.files||[])
      if(list.length){closePane();files(list)}
      e.target.value=''
    }}/>
    <aside className="left" aria-label="Library" inert={collapsed}>{library}</aside>
    <main>
      <header className="bar chat-bar">
        <IconButton className="mobile-left" label="Open library" onClick={()=>setPane('library')}><PanelLeftOpen/></IconButton>
        {collapsed&&<IconButton className="desktop-left" label="Expand library" onClick={()=>setCollapsed(false)}><PanelLeftOpen/></IconButton>}
        <div className="title flex items-center min-w-0">
          <FileText/><strong className="truncate" title={doc?.filename}>{doc?.filename||'Workspace'}</strong>
        </div>
        {doc&&<details ref={menu}>
          <summary aria-label="Document actions" title="Document actions"><Ellipsis/></summary>
          <div className="dropdown">
            <Button disabled={!!busy} onClick={reindex}><RefreshCw/>Reindex PDF</Button>
            <Button disabled={!!busy} className="remove" onClick={()=>{if(menu.current)menu.current.open=false;setDeleting(true)}}><Trash2/>Delete PDF</Button>
          </div>
        </details>}
        <div className="bar-actions ml-auto flex items-center">
          {doc&&<Button variant="outline" aria-label="New chat" title="New chat" className="new-chat" disabled={!!busy} onClick={reset}><SquarePen/><span>New chat</span></Button>}
          <IconButton label={dark?'Switch to light theme':'Switch to dark theme'}
            onClick={()=>setDark(!dark)}>{dark?<Sun/>:<Moon/>}</IconButton>
          {hidden&&<IconButton className="desktop-right" label="Show source viewer" onClick={()=>setHidden(false)}><PanelRightOpen/></IconButton>}
          <IconButton className="mobile-right" label="Open source viewer" onClick={()=>setPane('evidence')}><PanelRightOpen/></IconButton>
        </div>
      </header>
      {!!doc?.skipped&&<p className="warning"><CircleAlert/>{doc.skipped} pages without readable text skipped. Try OCR.</p>}
      <div className="feed scroll" ref={feed} role="log" aria-label="Conversation">
        {opening?<div className="waiting"><Skeleton className="h-14 w-2/3 ml-auto"/><Skeleton className="h-28 w-5/6"/></div>:
          !turns.length?<Welcome key={doc?.id} {...shared} fill={fill}/>:
          turns.map((t,i)=><Message key={i} turn={t} cite={r=>showSource(r,t)} notify={setNotice}
            fill={!busy&&!draft&&i===turns.length-1?fill:undefined}
            pending={i===turns.length-1&&['Selecting key passages','Finding evidence'].includes(busy)}/>)}
      </div>
      {busy&&<div className="status" role="status"><LoaderCircle className="animate-spin"/>{busy}</div>}
      <Composer {...shared} draft={draft} change={setDraft}/>
    </main>
    <aside className="right" aria-label="Source viewer" inert={hidden}>{viewer}</aside>
    {pane==='library'&&<Dialog kind="drawer library" title="Library" close={closePane}>{library}</Dialog>}
    {pane==='evidence'&&<Dialog kind="drawer evidence" title="Source viewer" close={closePane}>{viewer}</Dialog>}
    {pane==='overview'&&<Dialog title="Library overview" close={closePane}><Overview {...documents}/></Dialog>}
    {deleting&&doc&&<Dialog title="Delete document?" close={()=>setDeleting(false)}>
      <div className="confirm"><p>Removing <strong>{doc.filename}</strong> will also delete all its conversations. This cannot be undone.</p>
        <div className="flex justify-end gap-3"><Button variant="outline" onClick={()=>setDeleting(false)}>Cancel</Button>
        <Button variant="danger" onClick={remove}><Trash2/>Delete PDF</Button></div>
      </div>
    </Dialog>}
    {zoom&&doc&&<Dialog title={doc.filename} kind="zoom" close={()=>setZoom(false)}>
      <div className="scroll"><img src={src} alt={'Page '+page}/></div><Pager {...pdf}/>
    </Dialog>}
    {drag&&<div className="drag-mask"><UploadCloud/>Drop PDFs to upload</div>}
    {notice&&<Reveal className="toast"><div role="alert">{notice}</div>
      <IconButton label="Dismiss" onClick={()=>setNotice('')}><X/></IconButton></Reveal>}
  </div>
}
const accountModule = '/auth.js'
import(/* @vite-ignore */ accountModule).then(({authenticate}) =>
  authenticate(() => createRoot(document.getElementById('root')!).render(<App/>)))
