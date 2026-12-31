import type {Doc, Turn} from './api.ts'

// Only use terms from validated passages. Suggestions are editable and never auto-sent.
export function followUps(turn:Turn):string[]{
  const counts=new Map<string,{label:string;count:number}>()
  const stop=new Set('about above after also answer before being below between could document example first following from further have into more other page question should some that their there these they this those using what when where which while will with would'.split(' '))
  for(const ref of turn.citations){
    for(const label of ref.text.match(/[\p{L}][\p{L}\p{N}_-]*/gu)??[]){
      const term=label.toLowerCase()
      if(stop.has(term)||label.length>36||(label.length<5&&!/^[A-Z]{2,}$/.test(label)))continue
      const previous=counts.get(term)
      counts.set(term,{label:previous?.label??label,count:(previous?.count??0)+1})
    }
  }
  return [...counts.values()].filter(t=>t.count>=2||/^[A-Z]{2,}/.test(t.label))
    .sort((a,b)=>b.count-a.count).map(t=>'What does the document say about “'+t.label+'”?')
    .filter(q=>q!==turn.question).slice(0,2)
}

export type SortOrder = 'newest'|'oldest'|'name'|'pages'

export function findDocuments(docs:Doc[], search:string, order:SortOrder){
  const query=search.trim().toLocaleLowerCase()
  return docs.filter(doc=>doc.filename.toLocaleLowerCase().includes(query)).sort((a,b)=>{
    switch(order){
      case 'name': return a.filename.localeCompare(b.filename,undefined,{numeric:true,sensitivity:'base'})
      case 'pages': return b.pages-a.pages || b.id-a.id
      case 'oldest': return a.id-b.id
      case 'newest': return b.id-a.id
    }
  })
}

export function responseText(turn:Turn){
  if(!turn.citations.length)return turn.answer
  return turn.citations.map(r=>
    r.text+'\n— '+r.filename+' · Page '+r.page+' · Chunk '+r.chunk_id
  ).join('\n\n')
}

export function exportResponse(turn:Turn){
  const text='Foliquire\n\n'+turn.question+'\n\n'+responseText(turn)+'\n'
  const file=new Blob([text],{type:'text/plain;charset=utf-8'})
  const link=document.createElement('a')
  link.href=URL.createObjectURL(file)
  link.download='foliquire-response.txt'
  link.click()
  setTimeout(()=>URL.revokeObjectURL(link.href),30000)
}
