import MarkdownIt from 'markdown-it';
import { katex } from '@mdit/plugin-katex';
import { findMentionedMolecules, moleculeViewerPath } from './molecule-catalog.js';
import available3D from './molecule-assets/available-3d.json';
import './styles.css';
import './sidebar.js';

const markdown = new MarkdownIt({ html: false, breaks: false })
  .disable('image')
  .use(katex, { throwOnError: false, trust: false, errorColor: "currentColor" });

const $ = (id) => document.getElementById(id);
const composer = $('composer');
const question = $('question');
const send = composer.querySelector('button');
const conversation = $('conversation');
const viewport = $('viewport');
const announcement = $('announcement');
let activeRequest;

function showHistory(show) {
  $('hero').hidden = show;
  conversation.hidden = !show;
}

function nearConversationEnd() {
  const scroller = getComputedStyle(viewport).overflowY === 'visible'
    ? document.scrollingElement : viewport;
  return scroller.scrollHeight - scroller.scrollTop - scroller.clientHeight < 100;
}

function showLatest(message) {
  message.scrollIntoView({ block: 'end' });
}

function addMoleculeLinks(assistant, text) {
  const matches = findMentionedMolecules(text).filter(({ cid }) => available3D.includes(cid));
  if (!matches.length) return;

  const links = document.createElement('nav');
  links.className = 'answer-molecules';
  links.setAttribute('aria-label', 'Molecules mentioned in this answer');
  for (const { cid, name } of matches) {
    const link = document.createElement('a');
    link.href = moleculeViewerPath(cid, '3d');
    link.target = '_blank';
    link.rel = 'noopener';
    link.textContent = `View ${name} in 3D`;
    const hint = document.createElement('span');
    hint.className = 'sr-only';
    hint.textContent = ' (opens in a new tab)';
    link.append(hint);
    links.append(link);
  }
  assistant.append(links);
}

async function* readEvents(body) {
  const reader = body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = '';
  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) return;
      buffer += value;
      let separator;
      while ((separator = /\r?\n\r?\n/.exec(buffer))) {
        const event = buffer.slice(0, separator.index);
        buffer = buffer.slice(separator.index + separator[0].length);
        const data = event.split(/\r?\n/)
          .filter((line) => line.startsWith('data:'))
          .map((line) => line.slice(5).replace(/^ /, ''))
          .join('\n');
        if (data) yield JSON.parse(data);
      }
    }
  } finally {
    await reader.cancel().catch(() => {});
    reader.releaseLock();
  }
}

$('clear').addEventListener('click', () => {
  activeRequest?.abort();
  activeRequest = undefined;
  conversation.replaceChildren();
  showHistory(false);
  announcement.textContent = 'Chat cleared.';
  send.disabled = false;
  question.focus();
});

question.addEventListener('keydown', (event) => {
  if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    if (!activeRequest) composer.requestSubmit();
  }
});

composer.addEventListener('submit', async (event) => {
  event.preventDefault();
  if (activeRequest) return;
  const prompt = question.value.trim();
  if (prompt.length < 3) {
    question.setCustomValidity('Enter at least 3 characters.');
    question.reportValidity();
    return;
  }

  const request = new AbortController();
  activeRequest = request;
  send.disabled = true;
  question.value = '';
  showHistory(true);

  const user = document.createElement('article');
  user.className = 'message user';
  const label = document.createElement('p');
  label.className = 'user-label';
  label.textContent = 'You';
  const text = document.createElement('p');
  text.className = 'user-text';
  text.textContent = prompt;
  user.append(label, text);

  const assistant = document.createElement('article');
  assistant.className = 'message assistant';
  assistant.setAttribute('aria-label', 'BioVerse answer');
  const loader = $('loader').content.firstElementChild.cloneNode(true);
  const answer = document.createElement('div');
  answer.className = 'answer';
  assistant.append(loader, answer);
  conversation.append(user, assistant);
  announcement.textContent = 'Searching literature.';
  showLatest(user);

  let answerText = '';
  let complete = false;
  try {
    const response = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question: prompt }),
      signal: request.signal,
    });
    if (!response.ok) {
      const data = await response.json().catch(() => null);
      throw new Error(typeof data?.detail === 'string' ? data.detail : 'The request failed. Please try again.');
    }
    if (!response.body) throw new Error('The answer stream is unavailable.');

    for await (const data of readEvents(response.body)) {
      if (request.signal.aborted) return;
      if (data.error) throw new Error("BioVerse could not finish this answer. Please try again.");
      if (data.done) {
        complete = true;
        break;
      }
      if (typeof data.token !== 'string') continue;
      const follow = nearConversationEnd();
      answerText += data.token;
      loader.remove();
      answer.innerHTML = markdown.render(answerText);
      if (follow) showLatest(assistant);
    }
    if (!complete) throw new Error('The answer stream ended early. Please try again.');
    if (request.signal.aborted) return;
    const follow = nearConversationEnd();
    addMoleculeLinks(assistant, answer.textContent);
    if (follow) showLatest(assistant);
    announcement.textContent = 'Answer ready. ' + answer.textContent.trim();
  } catch (error) {
    if (request.signal.aborted) return;
    answer.textContent = error.message || 'The answer stream failed. Please try again.';
    announcement.textContent = answer.textContent;
  } finally {
    loader.remove();
    if (activeRequest === request) {
      activeRequest = undefined;
      send.disabled = false;
    }
  }
});

question.addEventListener('input', () => question.setCustomValidity(''));

fetch('/api/library/stats')
  .then((response) => {
    if (!response.ok) throw new Error();
    return response.json();
  })
  .then(({ documents }) => {
    if (!Number.isInteger(documents) || documents < 0) return;
    $('paper-count').textContent = documents.toLocaleString() + (documents === 1 ? ' paper indexed' : ' papers indexed');
  })
  .catch(() => {});
