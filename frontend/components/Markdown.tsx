import {Fragment, type ReactNode} from 'react'
import {marked, type MarkedToken, type Token} from 'marked'

// Render only inert React nodes. Keep HTML, links and remote images literal.
function render(tokens:Token[],depth=0):ReactNode{
  const nest=(children:Token[])=>render(children,depth+1)
  function node(t:MarkedToken):ReactNode{
    if(depth>18)return t.raw
    switch(t.type){
      case 'space':return null
      case 'text':return t.tokens?nest(t.tokens):t.text
      case 'paragraph':return <p>{nest(t.tokens)}</p>
      case 'heading':return <h3>{nest(t.tokens)}</h3>
      case 'strong':return <strong>{nest(t.tokens)}</strong>
      case 'em':return <em>{nest(t.tokens)}</em>
      case 'del':return <del>{nest(t.tokens)}</del>
      case 'br':return <br/>
      case 'hr':return <hr/>
      case 'blockquote':return <blockquote>{nest(t.tokens)}</blockquote>
      case 'codespan':return <code>{t.text}</code>
      case 'code':return <pre tabIndex={0}><code>{t.text}</code></pre>
      case 'list':return t.ordered?<ol start={t.start||1}>{nest(t.items)}</ol>:<ul>{nest(t.items)}</ul>
      case 'list_item':return <li>{nest(t.tokens)}</li>
      case 'table':return <div className="table-wrap" tabIndex={0}><table>
        <thead><tr>{t.header.map((c,i)=><th key={i}>{nest(c.tokens)}</th>)}</tr></thead>
        <tbody>{t.rows.map((row,i)=><tr key={i}>{row.map((c,j)=><td key={j}>{nest(c.tokens)}</td>)}</tr>)}</tbody>
      </table></div>
      default:return t.raw
    }
  }
  return tokens.map((t,i)=><Fragment key={i}>{node(t as MarkedToken)}</Fragment>)
}

export function Markdown({text}:{text:string}){
  return <div className="prose">{render(marked.lexer(text,{gfm:true,breaks:true}))}</div>
}
