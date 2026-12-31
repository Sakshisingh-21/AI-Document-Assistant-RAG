import test from 'node:test'
import assert from 'node:assert/strict'
import {readAnswer} from './api.ts'

test('handles split UTF-8 and multiple events in one packet',async()=>{
  const bytes=new TextEncoder().encode('{"citation":{"text":"é"}}\n{"done":true,"chat_id":7}\n')
  const res=new Response(new ReadableStream({start(c){
    const i=bytes.indexOf(195)+1
    c.enqueue(bytes.slice(0,i)); c.enqueue(bytes.slice(i)); c.close()
  }}))
  const refs=[]
  assert.equal((await readAnswer(res,r=>refs.push(r))).chat_id,7)
  assert.deepEqual(refs,[{text:'é'}])
})
test('displays streamed errors',()=>assert.rejects(readAnswer(new Response('{"error":"Offline"}\n')),/Offline/))
test('rejects truncated answers',()=>assert.rejects(readAnswer(new Response('')),/interrupted/))
test('preserves API errors',()=>assert.rejects(readAnswer(new Response('{"detail":"Missing"}',{status:404})),/Missing/))
