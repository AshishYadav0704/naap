// Test double for the browser speech recogniser: lets a script "speak" Hindi/Hinglish
// transcripts into the real app, exactly as Chrome's recogniser would deliver them.
(() => {
  class FakeRecognition {
    constructor() { this.lang = 'hi-IN'; this.continuous = false; this.interimResults = false; this.maxAlternatives = 1; this.running = false }
    start() { this.running = true; window.__rec = this; window.__recStarts = (window.__recStarts || 0) + 1 }
    stop() { this.running = false; setTimeout(() => this.onend && this.onend(), 10) }
    abort() { this.running = false; setTimeout(() => this.onend && this.onend(), 10) }
  }
  window.SpeechRecognition = FakeRecognition
  window.webkitSpeechRecognition = FakeRecognition
  window.__say = (text) => {
    const rec = window.__rec
    if (!rec || !rec.running) return 'not-listening'
    const words = text.split(' ')
    const partial = words.slice(0, Math.max(1, Math.ceil(words.length / 2))).join(' ')
    const mk = (t, fin) => { const r = [{ transcript: t }]; r.isFinal = fin; return r }
    rec.onresult && rec.onresult({ resultIndex: 0, results: [mk(partial, false)] })
    setTimeout(() => rec.onresult && rec.onresult({ resultIndex: 0, results: [mk(text, true)] }), 120)
    return 'ok'
  }
  window.__spoken = []
  if (window.speechSynthesis) {
    window.speechSynthesis.speak = (u) => { window.__spoken.push(u.text); setTimeout(() => u.onend && u.onend(), 40) }

  }
})();
