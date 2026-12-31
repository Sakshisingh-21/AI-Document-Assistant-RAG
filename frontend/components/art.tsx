export function Brand(){
  return <div className="brand flex items-center">
    <img src="/mark.svg" alt="" width="34" height="34"/>
    <span>Foli<b>quire</b></span>
  </div>
}

export function PDFIcon(){
  return <svg className="pdf-icon" width="31" height="36" viewBox="0 0 31 36" fill="none" aria-hidden>
    <path d="M5 4q0-3 3-3h12l9 9v21q0 4-4 4H9q-4 0-4-4z" fill="#fff2f1" stroke="#efaba7"/>
    <path d="M20 1v6q0 3 3 3h6" fill="#ffd3ce" stroke="#efaba7"/>
    <rect y="15" width="25" height="14" rx="3" fill="#d84949"/>
    <text x="4" y="25" fill="white" fontSize="8.5" fontWeight="750">PDF</text>
  </svg>
}

// Folded leaves echo the split in the wordmark's open book.
export function BookArt(){
  return <svg className="book-art" viewBox="0 0 240 140" fill="none" aria-hidden>
    <defs>
      <linearGradient id="cover" x1="0" y1="0" x2="0.9" y2="1"><stop stopColor="#9985ff"/><stop offset="1" stopColor="#4935c9"/></linearGradient>
      <linearGradient id="leaf" x1="0" y1="0" x2="1" y2="0.7"><stop stopColor="#fdfdff"/><stop offset="1" stopColor="#c9bfff"/></linearGradient>
      <linearGradient id="edge"><stop stopColor="#6853ec"/><stop offset="1" stopColor="#b7a4ff"/></linearGradient>
      <radialGradient id="air"><stop stopColor="#9f84ff" stopOpacity=".28"/><stop offset="1" stopColor="#a390fc" stopOpacity="0"/></radialGradient>
      <path id="spark" d="M0-14Q1-1 13 0 1 1 0 14-1 1-13 0-1-1 0-14"/>
    </defs>
    <ellipse cx="120" cy="77" rx="120" ry="62" fill="url(#air)"/>
    <ellipse cx="120" cy="114" rx="78" ry="12" fill="url(#air)"/>
    <g stroke="#9a88f5" strokeWidth="1.2" strokeDasharray="2 5" opacity=".7">
      <path d="M51 91C-6 74 44 24 104 29M146 29c54 2 93 35 44 62"/>
    </g>
    <path d="M120 114Q93 99 58 97L45 50q44 0 75 21 31-21 75-21l-13 47q-35 2-62 17Z" fill="url(#cover)" stroke="#4d38c9" strokeWidth="2" strokeLinejoin="round"/>
    <path d="M120 111Q96 92 62 92L51 43q37 0 69 24 32-24 69-24l-11 49q-34 0-58 19Z" fill="#ab9bf9" stroke="#8973e9"/>
    <path d="M120 110Q96 88 67 87L60 36q31 2 60 31 29-29 60-31l-7 51q-29 1-53 23Z" fill="url(#leaf)" stroke="#9885ed"/>
    <path d="M120 110Q104 89 80 82L75 29q26 8 45 38Z" fill="url(#leaf)" stroke="#a695f9"/>
    <path d="M120 110q16-21 40-28l5-53q-26 8-45 38Z" fill="url(#edge)"/>
    <path d="M120 110q8-19 26-34l3-41q-19 12-29 32" fill="url(#leaf)"/>
    <use href="#spark" transform="translate(119 29) scale(1.28)" fill="#7755f0"/>
    <use href="#spark" transform="translate(181 17) scale(.6)" fill="#b49aff"/>
    <use href="#spark" transform="translate(36 85) scale(.7)" fill="#9376fa"/>
    <use href="#spark" transform="translate(200 92) scale(.45)" fill="#6744ed"/>
    <circle cx="53" cy="24" r="2.8" fill="#b09bff"/><circle cx="214" cy="53" r="2.6" fill="#7c67f3"/>
  </svg>
}
