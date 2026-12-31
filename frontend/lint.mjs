import ts from 'typescript'
import {readFileSync,readdirSync} from 'node:fs'

// Enforce safe rendering and accessible controls alongside TypeScript diagnostics.
const files=['api.ts','actions.ts','main.tsx',...readdirSync('components').filter(f=>f.endsWith('.tsx')).map(f=>'components/'+f)]
let issues=0
for(const file of files){
  const tree=ts.createSourceFile(file,readFileSync(file,'utf8'),ts.ScriptTarget.Latest,true)
  function visit(node){
    function report(message){
      const {line}=tree.getLineAndCharacterOfPosition(node.getStart())
      console.error(file+'('+(line+1)+') '+message)
      issues++
    }
    if(node.kind===ts.SyntaxKind.AnyKeyword)report('Avoid explicit any')
    if(ts.isJsxAttribute(node)&&node.name.getText()==='dangerouslySetInnerHTML')report('Render untrusted text with React nodes')
    if(ts.isJsxOpeningElement(node)||ts.isJsxSelfClosingElement(node)){
      const attr=name=>node.attributes.properties.some(p=>ts.isJsxAttribute(p)&&p.name.getText()===name)
      const tag=node.tagName.getText()
      if(tag==='img'&&!attr('alt'))report('Missing alternative text')
      if(tag==='IconButton'&&!attr('label'))report('Missing accessible name')
      if(['div','span','p'].includes(tag)&&attr('onClick'))report('Use a keyboard accessible button')
    }
    ts.forEachChild(node,visit)
  }
  visit(tree)
}
if(issues)process.exitCode=1
else console.log('UI lint passed for '+files.length+' files')
