const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms))

const html2Element = (htmlString) => {
  const doc = new DOMParser().parseFromString(htmlString, 'text/html')
  return doc.body.firstElementChild
}

// Show a one-line message at the top of the page and remove it after a delay
const showMessage = async (msgObj) => {
  // Fill in the defaults
  msgObj = Object.assign({
    type: 'info',
    content: '',
    html: false,
    duration: 3000
  }, msgObj)
  // Whether a message container exists
  let $container = document.getElementById('msg-container')
  if (!$container) {
    // Create the message container
    $container = html2Element('<div id="msg-container"></div>')
    document.body.appendChild($container)
  }
  // Create the message element
  const $msg = html2Element('<div class="msg msg-fade"></div>')
  // Two spans: the message icon and the message text
  const $content = html2Element('<span></span>')

  // Fill the content, using text or html depending on the html flag
  if (msgObj.html) {
    $content.innerHTML = msgObj.content
  } else {
    $content.textContent = msgObj.content
  }
  // Set the icon by message type
  $msg.innerHTML = `<span class="msg-icon">${SVG_CODE[msgObj.type]}</span>`
  $msg.appendChild($content)
  $container.appendChild($msg)
  // Make sure the animation runs
  await delay(0)
  $msg.classList.remove('msg-fade')
  // Wait for the animation to finish
  await delay(200)
  // Teardown function
  const destroy = async () => {
    // Add the fade-out animation
    $msg.classList.add('msg-fade')
    // Remove the element once the animation ends
    await delay(200)
    $msg.remove()
    // Remove the container when it holds no message
    if (!$container.children.length) {
      $container.remove()
    }
  }
  // duration 0 means it never auto-dismisses
  if (msgObj.duration === 0) {
    return destroy
  }
  // Auto-dismiss timer
  let timer = setTimeout(destroy, msgObj.duration)
  // Mouse events: hovering cancels the auto dismiss
  $msg.addEventListener('mouseenter', () => {
    clearTimeout(timer)
  })
  // Restart the timer on mouse leave
  $msg.addEventListener('mouseleave', () => {
    timer = setTimeout(destroy, msgObj.duration)
  })
  return destroy
}

const request = {
  baseURL: './',
  parse: async function(resp) {
    const text = await resp.text()
    try {
      return JSON.parse(text)
    } catch (e) {
      return text
    }
  },
  stringify: function(dict) {
    const result = []
    for (let key in dict) {
      if (!dict.hasOwnProperty(key)) {
        continue
      }
      // Empty values are dropped
      if (String(dict[key])) {
        result.push(`${key}=${encodeURIComponent(dict[key])}`)
      }
    }
    return result.join('&')
  },
  get: async function(path, data, parseFunc) {
    const response = await fetch(`${this.baseURL}${path}?${this.stringify(data)}`)
    if (response.redirected) {
      window.location.href = response.url
    }
    return await (parseFunc||this.parse)(response)
  },
  post: async function(path, data, parseFunc) {
    if (typeof data === 'object') {
      data = JSON.stringify(data)
    }
    const response = await fetch(`${this.baseURL}${path}`, {
      method: 'POST',
      body: data
    })
    if (response.redirected) {
      window.location.href = response.url
    }
    return await (parseFunc||this.parse)(response)
  }
}