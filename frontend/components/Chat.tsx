import {ArrowUp, ArrowUpRight, BookOpenText, ChevronRight, Copy, Download, FileText, Lightbulb, ListChecks, Paperclip, Sparkles, UploadCloud} from 'lucide-react'
import {exportResponse,followUps,responseText} from '../actions.ts'
import type {Doc,Ref,Turn} from '../api'
import {BookArt} from './art'
import {Button,IconButton,Reveal,Textarea} from './ui'
import {Markdown} from './Markdown'

type Props={doc?:Doc;busy:string;send:(summary?:boolean,preset?:string)=>void;pick:()=>void}
const insights='Which key findings, conclusions or recommendations are supported by this document?'

export function Welcome({doc,busy,send,pick,fill}:Props & {fill:(value:string)=>void}){
  return <Reveal className="welcome">
    <BookArt/>
    <h1>{doc?'Ask your document':'Start with a PDF'}</h1>
    <p>{doc?'Get answers with citations from your selected PDF.':'Upload documents to ask questions, get summaries, and check sources on the original page.'}</p>
    {doc?<div className="prompts">
      <Button disabled={!!busy} onClick={()=>send(true)}><span className="tile purple"><ListChecks/></span>Summarize this document<ArrowUpRight/></Button>
      <Button disabled={!!busy} onClick={()=>send(false,insights)}><span className="tile blue"><Lightbulb/></span>Extract key insights<ArrowUpRight/></Button>
      <Button disabled={!!busy} onClick={()=>fill('Which key terms should I know?')}><span className="tile green"><BookOpenText/></span>Which key terms should I know?<ArrowUpRight/></Button>
    </div>:<Button className="drop" disabled={!!busy} onClick={pick}><UploadCloud/><span>Drop your PDFs here <b>or browse files</b></span></Button>}
  </Reveal>
}

export function Message({turn,cite,pending,notify,fill}:{
  turn:Turn;cite:(r:Ref)=>void;pending:boolean;notify:(message:string)=>void
  fill?:(value:string)=>void
}){
  async function copy(){
    try{
      await navigator.clipboard.writeText(responseText(turn))
      notify('Response copied.')
    }catch{notify('Clipboard unavailable. Use Export to save the response.')}
  }
  return <article>
    <div className="bubble"><span className="sr-only">You asked </span>{turn.question}</div>
    <div className="assistant"><span><Sparkles/></span> Foliquire</div>
    {turn.citations.length?turn.citations.map((r,j)=><Reveal key={j} className="answer">
      <Markdown text={r.text}/>
      <Button className="cite" title={r.filename+' · Page '+r.page} onClick={()=>cite(r)}><FileText/>Page {r.page}<ChevronRight/></Button>
    </Reveal>):turn.answer?<Markdown text={turn.answer}/>:<div className="typing" aria-label="Finding evidence"><i/><i/><i/></div>}
    {turn.answer&&!pending&&<div className="answer-tools">
      <Button onClick={copy} title="Copy response with sources"><Copy/>Copy</Button>
      <Button onClick={()=>exportResponse(turn)} title="Save as a text file with sources"><Download/>Export</Button>
    </div>}
    {fill&&!pending&&followUps(turn).map(q=><Button className="followup" key={q} onClick={()=>fill(q)}>{q}<ArrowUpRight/></Button>)}
  </article>
}

export function Composer({doc,busy,pick,send,draft,change}:Props & {draft:string;change:(value:string)=>void}){
  return <div className="composer">
    <div className="box">
      <Textarea id="question" rows={2} maxLength={1500} aria-label="Question" value={draft} disabled={!doc||!!busy}
        placeholder={doc?'Ask a question about your document…':'Upload a PDF to ask a question…'}
        onChange={e=>change(e.target.value)} onKeyDown={e=>{
          if(e.key==='Enter'&&!e.shiftKey&&!e.nativeEvent.isComposing){e.preventDefault();send()}
        }}/>
      <div className="tools flex items-center">
        <IconButton disabled={!!busy} label="Upload PDFs" onClick={pick}><Paperclip/></IconButton>
        {doc&&<Button className="summary" disabled={!!busy} onClick={()=>send(true)}><ListChecks/>Summarize</Button>}
        {doc&&<IconButton label="Extract key insights" disabled={!!busy} onClick={()=>send(false,insights)}><Lightbulb/></IconButton>}
        <span className="ml-auto"/>
        {draft.length>=1300&&<small aria-live="polite">{draft.length}/1500</small>}
        <IconButton variant="primary" label="Send question" disabled={!doc||!!draft.trim()||!!busy} onClick={()=>send()}><ArrowUp/></IconButton>
      </div>
    </div>
    <p>Answers use exact excerpts. Check cited pages for context.</p>
  </div>
}
