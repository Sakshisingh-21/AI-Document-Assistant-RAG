async function account(action, body) {
  const response = await fetch('/api/auth/' + action, {
    method: body ? 'POST' : 'GET',
    headers: {'Content-Type': 'application/json', 'X-DocuMind': '1'},
    body: JSON.stringify(body), cache: 'no-store'
  })
  if (!response.headers.get('content-type')?.includes('application/json'))
    throw new Error('Account service unavailable. Check that the server is running.')
  const data = await response.json()
  if (!response.ok) throw new Error(data.detail)
  return data.email
}

export async function authenticate(open) {
  const css = document.createElement('link')
  css.rel = 'stylesheet'
  css.href = '/auth.css'
  document.head.append(css)
  const root = document.getElementById('root')
  const channel = new BroadcastChannel('foliquire-accounts')
  channel.onmessage = () => location.reload()
  window.addEventListener('pageshow', event => { if (event.persisted) location.reload() })
  function enter(email) {
    root.replaceChildren()
    const bar = document.createElement('div')
    bar.className = 'account-bar'
    bar.innerHTML = '<span></span><button type="button">Log out</button>'
    bar.firstChild.textContent = email
    const logout = bar.querySelector('button')
    logout.onclick = async () => {
      logout.disabled = true
      try {
        await account('logout', {})
        channel.postMessage('changed')
        location.reload()
      } catch (error) {
        logout.disabled = false
        alert(error.message)
      }
    }
    root.before(bar)
    async function check() {
      try {
        if (email !== await account('session')) location.reload()
      } catch { /* Retry when the server is available. */ }
    }
    window.addEventListener('focus', check)
    setInterval(check, 60000)
    open()
  }
  function show(signup, message = '') {
    root.innerHTML = `
      <section class="account-screen">
        <div class="account-art">
          <div class="account-brand"><img alt="" src="/mark.svg" width="36" height="36">Foliquire</div>
          <img class="reading" src="/reading.svg" alt="">
          <div class="account-caption">Read with the source in sight.</div>
          <p>Ask a question and follow the citation straight to the page in your PDF.</p>
        </div>
        <form class="account-card">
          <h1>${signup ? 'Create an account' : 'Welcome back'}</h1>
          <p>${signup ? 'Set up a private workspace on this device.' : 'Pick up where you left off.'}</p>
          <label for="email">Email address</label>
          <input id="email" name="email" type="email" placeholder="you@example.com" autocomplete="username" maxlength="254" required>
          <label for="password">Password</label>
          <div class="password-field">
            <input id="password" name="password" type="password" autocomplete="${signup ? 'new-password' : 'current-password'}" minlength="12" maxlength="256" required>
            <button type="button" aria-label="Show password" aria-pressed="false">Show</button>
          </div>
          ${signup ? '<small>Use at least 12 characters.</small><label for="confirm">Confirm password</label><input id="confirm" name="confirm" type="password" autocomplete="new-password" required>' : ''}
          <div role="alert"></div>
          <button type="submit">${signup ? 'Create account' : 'Log in'}</button>
          <footer>${signup ? 'Already have an account?' : 'New to Foliquire?'} <button type="button">${signup ? 'Log in' : 'Sign up'}</button></footer>
        </form>
      </section>`
    const form = root.querySelector('form')
    const toggle = form.querySelector('.password-field button')
    toggle.onclick = () => {
      const visible = form.elements.password.type === 'password'
      form.elements.password.type = visible ? 'text' : 'password'
      toggle.textContent = visible ? 'Hide' : 'Show'
      toggle.setAttribute('aria-pressed', String(visible))
      toggle.setAttribute('aria-label', toggle.textContent + ' password')
    }
    const error = form.querySelector('[role=alert]')
    error.textContent = message
    form.querySelector('footer button').onclick = () => { show(!signup); document.getElementById('email').focus() }
    form.onsubmit = async event => {
      event.preventDefault()
      const fields = new FormData(form)
      const password = fields.get('password')
      if (signup && fields.get('confirm') !== password) {
        error.textContent = 'Passwords do not match.'
        return
      }
      error.textContent = ''
      const buttons = form.querySelectorAll('button')
      buttons.forEach(button => button.disabled = true)
      try {
        const email = await account(signup ? 'signup' : 'login', {email: fields.get('email'), password})
        channel.postMessage('changed')
        enter(email)
      } catch (err) {
        error.textContent = err.message
        buttons.forEach(button => button.disabled = false)
      }
    }
  }
  try {
    const email = await account('session')
    if (email) enter(email)
    else show(false)
  } catch (err) { show(false, err.message) }
}
