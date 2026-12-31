import {useEffect, useRef, type ComponentProps, type ReactNode} from 'react'
import {animate} from 'framer-motion/dom/mini'
import {X} from 'lucide-react'

// Adapted shadcn/ui primitives. The workspace owns its variants and color tokens.
export function Button({variant='ghost',className='',type='button', ...props}:
  ComponentProps<'button'> & {variant?:'ghost'|'primary'|'outline'|'danger'}) {
  return <button data-slot="button" data-variant={variant} type={type}
    className={'btn inline-flex shrink-0 items-center justify-center gap-2 rounded-xl transition-colors disabled:pointer-events-none '+className} {...props}/>
}
export function IconButton({label,className='', ...props}:ComponentProps<typeof Button> & {label:string}) {
  return <Button title={label} aria-label={label} className={'icon '+className} {...props}/>
}
export function Badge({children}: {children: ReactNode}) {
  return <span data-slot="badge" className="badge inline-flex items-center rounded-md tabular-nums">{children}</span>
}
export function Skeleton({className=''}:{className?:string}) {
  return <div data-slot="skeleton" aria-hidden className={'skeleton animate-pulse rounded-xl '+className}/>
}
export function Textarea(props:ComponentProps<'textarea'>){
  return <textarea data-slot="textarea" className="w-full resize-none bg-transparent outline-none" {...props}/>
}

export function Reveal({children,className=''}:{children:ReactNode;className?:string}){
  const el=useRef<HTMLDivElement>(null)
  useEffect(()=>{
    if(!el.current || matchMedia('(prefers-reduced-motion: reduce)').matches)return
    const player=animate(el.current,{opacity:[0,1],transform:['translateY(6px)','translateY(0px)']},
      {duration:0.23,ease:'easeOut'})
    return ()=>player.stop()
  },[])
  return <div className={className} ref={el}>{children}</div>
}

export function Dialog({title,close,children,kind=''}:{
  title:string;close:()=>void;children:ReactNode;kind?:string
}){
  const ref=useRef<HTMLDialogElement>(null)
  useEffect(()=>{
    const node=ref.current!
    node.showModal()
    return ()=>node.close()
  },[])
  return <dialog ref={ref} aria-label={title} className={kind}
    onCancel={e=>{e.preventDefault();close()}}
    onClick={e=>{if(e.target===e.currentTarget)close()}}>
    <div className="dialog-body">
      <div className="dialog-head"><h2 className="truncate" title={title}>{title}</h2>
        <IconButton label="Close dialog" onClick={close}><X/></IconButton></div>
      {children}
    </div>
  </dialog>
}
