import {registerHooks} from 'node:module'
import {readFileSync} from 'node:fs'
import ts from 'typescript'
import {createElement as h} from 'react'
import {renderToStaticMarkup as render} from 'react-dom/server'
import test from 'node:test'
import assert from 'node:assert/strict'
import {findDocuments,followUps,responseText} from './actions.ts'

// Test the same TSX components under Node without a DOM or dev server.
registerHooks({
  resolve(specifier, context, next){
    if(specifier.startsWith('./') && context.parentURL?.endsWith('.tsx') && !specifier.endsWith('.tsx')){
      return next(specifier+'.tsx', context)
    }
    return next(specifier,context)
  },
  load(url, context, next){
    if(!url.endsWith('.tsx'))return next(url,context)
    const {outputText}=ts.transpileModule(readFileSync(new URL(url),'utf8'),{
      fileName:url,compilerOptions:{module:ts.ModuleKind.ESNext,target:ts.ScriptTarget.ES2022,jsx:ts.JsxEmit.ReactJSX}
    })
    return {format:'module',shortCircuit:true,source:outputText}
  }
})
const {Markdown}=await import('./components/Markdown.tsx')
const {Composer,Message,Welcome}=await import('./components/Chat.tsx')
const {Library,Overview}=await import('./components/Library.tsx')
const {Viewer,Pager}=await import('./components/Viewer.tsx')

test('suggestions use repeated cited terms, exclude the current question and ignore uncited text',()=>{
  const turn={question:'?',answer:'',citations:[{text:'Retrieval and retrieval.'}]}
  const questions=followUps(turn)
  assert.equal(questions.length,1)
  assert.match(questions[0],/Retrieval/)
  assert.deepEqual(followUps({...turn,question:questions[0]}),[])
  assert.deepEqual(followUps({...turn,citations:[],answer:'Retrieval and retrieval.'}),[])
})
test('library search trims, ignores case and sorts without changing the source list',()=>{
  const docs=[{id:2,filename:'Memo 10.pdf',pages:4},{id:1,filename:'Memo 2.pdf',pages:6}]
  assert.equal(findDocuments(docs,' MEMO 2 ','newest').length,1)
  assert.equal(findDocuments(docs,'unknown','name').length,0)
  for(const order of ['name','oldest','pages'])assert.equal(findDocuments(docs,'',order)[0].id,1)
  assert.equal(docs[0].id,2)
})
test('copy and export preserve page references and only appear for completed turns',()=>{
  const turn={question:'?',answer:'A',citations:[{filename:'a.pdf',page:4,chunk_id:8,text:'A'}]}
  assert.equal(responseText(turn),'A\n— a.pdf · Page 4 · Chunk 8')
  assert.equal(responseText({...turn,citations:[]}),turn.answer)
  assert.match(render(h(Message,{turn})),/Copy.*Export/)
  assert.doesNotMatch(render(h(Message,{turn,pending:true})),/answer-tools/)
})

test('Markdown keeps untrusted HTML, images and links inert',()=>{
  const markup=render(h(Markdown,{text:'<script>alert(1)</script>\n\n![x](https://example.org) [link](javascript:void(0))'}))
  assert.doesNotMatch(markup,/<(script|img|a)\b/)
  assert.match(markup,/&lt;script&gt;/)
})
test('Markdown supports tables, lists, code and emphasis',()=>{
  const markup=render(h(Markdown,{text:'| A | B |\n|---|---|\n|1|2|\n\n- **bold**\n\n~~~js\n1+1\n~~~'}))
  for(const tag of ['table','th','td','ul','li','strong','pre','code'])assert.ok(markup.includes('</'+tag+'>'),tag)
})
test('empty workspace offers upload and disables the composer',()=>{
  const empty={busy:'',docs:[],chats:[],refs:[],draft:''}
  assert.match(render(h(Welcome,empty)),/browse files/)
  assert.match(render(h(Library,empty)),/No conversations yet/)
  assert.match(render(h(Overview,empty)),/Total pages<b>0/)
  assert.match(render(h(Composer,empty)),/<textarea[^>]*disabled/)
  assert.match(render(h(Viewer,empty)),/No citations yet/)
})
test('real local PDF, history and source components',{skip:!process.env.UI_VERIFY_URL},async()=>{
  const get=async path=>{
    const res=await fetch(process.env.UI_VERIFY_URL+'/api/documents'+path)
    assert.equal(res.status,200)
    return res.json()
  }
  const docs=await get('')
  const doc=docs[0]
  const chats=await get('/'+doc.id+'/chats')
  const turns=await get('/'+doc.id+'/chats/'+chats[0].id)
  const turn=turns.find(t=>t.citations.length)
  assert.ok(turn)
  const first=turn.citations[0]
  const src='/api/documents/'+doc.id+'/pages/'+first.page
  const props={doc,docs,chats,cid:chats[0].id,busy:'',page:first.page,refs:turn.citations,src}
  assert.match(render(h(Library,props)),/aria-current="page"/)
  assert.match(render(h(Overview,props)),/pages with readable text/)
  assert.match(render(h(Welcome,props)),/Summarize this document/)
  assert.ok(render(h(Message,{turn})).includes('Page '+first.page))
  assert.ok(render(h(Viewer,props)).includes(src))
  assert.match(render(h(Pager,{...props,page:1})),/aria-label="Previous page"[^>]*disabled/)
  assert.equal((await fetch(process.env.UI_VERIFY_URL+src)).headers.get('content-type'),'image/png')
})
