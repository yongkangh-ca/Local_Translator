// Makes the page work: translates while the user types, and handles the buttons.
// translate_api.js talks to the server.

import { prepareModel, requestTranslation } from './translate_api.js';

// Wait for a short pause in the typing, so not every letter starts a translation
const TYPING_PAUSE_MS = 500;
const COPIED_MESSAGE_MS = 1500;
const STORED_GLOSSARY = 'glossary';
const STORED_LANGUAGE = 'language';
const STORED_MODEL = 'model';
const LOADING_MESSAGE = 'Loading the model...';

const elements = {
  source: document.getElementById('source'),
  translation: document.getElementById('translation'),
  language: document.getElementById('language'),
  model: document.getElementById('model'),
  glossary: document.getElementById('glossary'),
  glossaryPanel: document.getElementById('glossary-panel'),
  showGlossary: document.getElementById('show-glossary'),
  status: document.getElementById('status'),
  characterCount: document.getElementById('character-count'),
  resultInfo: document.getElementById('result-info'),
  copy: document.getElementById('copy'),
};

let typingTimer = null;
let runningRequest = null; // an AbortController while a translation is running

// ---- Translating ----

async function translateNow() {
  clearTimeout(typingTimer);
  runningRequest?.abort();
  runningRequest = null;
  if (!elements.source.value.trim()) {
    showEmptyResult();
    return;
  }
  const thisRequest = new AbortController();
  runningRequest = thisRequest;
  showStatus('Translating...');
  const order = {
    model: elements.model.value,
    text: elements.source.value,
    language: elements.language.value,
    glossary: elements.glossary.value,
  };
  try {
    await requestTranslation(order, thisRequest.signal, makeEventHandler());
  } catch (error) {
    // Hanging up is not a problem: a newer translation has already started
    if (thisRequest.signal.aborted) return;
    showError(describeError(error));
  } finally {
    if (runningRequest === thisRequest) runningRequest = null;
  }
}

function makeEventHandler() {
  const startTime = performance.now();
  let pieceTexts = [];
  let target = '';
  return (event) => {
    if (event.type === 'loading') {
      showStatus(LOADING_MESSAGE);
    } else if (event.type === 'start') {
      showStatus('Translating...');
      target = event.target;
      pieceTexts = new Array(event.pieceCount).fill('');
    } else if (event.type === 'text') {
      pieceTexts[event.piece] += event.text;
      elements.translation.textContent = pieceTexts.join('');
      elements.translation.lang = target === 'English' ? 'en' : '';
    } else if (event.type === 'restart') {
      pieceTexts[event.piece] = '';
    } else if (event.type === 'done') {
      const seconds = (performance.now() - startTime) / 1000;
      elements.resultInfo.textContent = `${target}, ${seconds.toFixed(1)} s`;
      showStatus('Ready');
    } else if (event.type === 'error') {
      showError(event.message);
    }
  };
}

function translateAfterPause() {
  clearTimeout(typingTimer);
  typingTimer = setTimeout(translateNow, TYPING_PAUSE_MS);
}

// ---- Showing things ----

function showStatus(message) {
  elements.status.textContent = message;
  elements.status.classList.remove('is-error');
}

function showError(message) {
  elements.status.textContent = message;
  elements.status.classList.add('is-error');
  elements.resultInfo.textContent = 'Not complete';
}

function showEmptyResult() {
  elements.translation.textContent = '';
  elements.resultInfo.textContent = '';
  showStatus('Ready');
}

function showCharacterCount() {
  const count = elements.source.value.length;
  elements.characterCount.textContent = `${count.toLocaleString('en')} characters`;
}

async function loadModel() {
  showStatus(LOADING_MESSAGE);
  try {
    await prepareModel(elements.model.value);
    // A translation may already be running, and its message is more important
    if (!runningRequest) showStatus('Ready');
  } catch (error) {
    showError(describeError(error));
  }
}

function describeError(error) {
  // fetch throws a TypeError when no server answers
  return error instanceof TypeError ? 'Local Translator had a problem. Close the window and start it again.' : error.message;
}

// ---- Typing and buttons ----

function handleSourceChange(event) {
  showCharacterCount();
  // While an IME (Chinese typing) is open, the text still holds half-typed letters
  if (event?.isComposing) return;
  translateAfterPause();
}

function setSource(text) {
  elements.source.value = text;
  showCharacterCount();
  elements.source.focus();
  translateNow();
}

function swapSides() {
  // A chosen language would translate the text into the language it already has
  elements.language.value = 'auto';
  localStorage.setItem(STORED_LANGUAGE, 'auto');
  setSource(elements.translation.textContent);
}

async function copyTranslation() {
  await navigator.clipboard.writeText(elements.translation.textContent);
  elements.copy.textContent = 'Copied';
  setTimeout(() => (elements.copy.textContent = 'Copy'), COPIED_MESSAGE_MS);
}

function toggleGlossary() {
  elements.glossaryPanel.hidden = !elements.glossaryPanel.hidden;
  elements.showGlossary.setAttribute('aria-expanded', String(!elements.glossaryPanel.hidden));
}

function restoreSettings() {
  elements.glossary.value = localStorage.getItem(STORED_GLOSSARY) ?? '';
  restoreChoice(elements.language, STORED_LANGUAGE);
  restoreChoice(elements.model, STORED_MODEL);
}

function restoreChoice(selectElement, storedName) {
  const storedValue = localStorage.getItem(storedName);
  // An older version may have stored a choice that is no longer in the list
  const isInList = [...selectElement.options].some((option) => option.value === storedValue);
  if (isInList) selectElement.value = storedValue;
}

async function changeModel() {
  localStorage.setItem(STORED_MODEL, elements.model.value);
  if (elements.source.value.trim()) await translateNow();
  else await loadModel();
}

function connectEvents() {
  elements.source.addEventListener('input', handleSourceChange);
  elements.source.addEventListener('compositionend', () => handleSourceChange());
  elements.glossary.addEventListener('input', () => {
    localStorage.setItem(STORED_GLOSSARY, elements.glossary.value);
    translateAfterPause();
  });
  elements.language.addEventListener('change', () => {
    localStorage.setItem(STORED_LANGUAGE, elements.language.value);
    translateNow();
  });
  elements.model.addEventListener('change', changeModel);
  document.getElementById('translate').addEventListener('click', translateNow);
  document.getElementById('clear').addEventListener('click', () => setSource(''));
  document.getElementById('swap').addEventListener('click', swapSides);
  elements.copy.addEventListener('click', copyTranslation);
  elements.showGlossary.addEventListener('click', toggleGlossary);
  document.addEventListener('keydown', (event) => {
    if (event.ctrlKey && event.key === 'Enter') translateNow();
  });
}

restoreSettings();
connectEvents();
showCharacterCount();
loadModel();
