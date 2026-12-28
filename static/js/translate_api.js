// Talks to app.py: asks for a translation and reads the events that come back.
// The list of events is at the top of translator/translation.py.

/**
 * Send the text and call onEvent for each event that arrives.
 * abortSignal hangs up, and the server then stops the work.
 */
export async function requestTranslation(order, abortSignal, onEvent) {
  const response = await postJson('/api/translate', order, abortSignal);
  await readEventLines(response.body, onEvent);
}

/** Load a model. This ends when the model is ready, which can take several seconds. */
export async function prepareModel(modelName) {
  await postJson('/api/prepare', { model: modelName });
}

async function postJson(address, content, abortSignal) {
  const response = await fetch(address, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(content),
    signal: abortSignal,
  });
  if (!response.ok) throw new Error(await readErrorMessage(response));
  return response;
}

async function readErrorMessage(response) {
  try {
    return (await response.json()).error;
  } catch {
    return 'Something went wrong. Please try again.';
  }
}

async function readEventLines(responseBody, onEvent) {
  const reader = responseBody.pipeThrough(new TextDecoderStream()).getReader();
  let unfinishedLine = '';
  while (true) {
    const { value, done } = await reader.read();
    if (done) return;
    // The network cuts the text anywhere, so the last line may still miss its end
    const lines = (unfinishedLine + value).split('\n');
    unfinishedLine = lines.pop();
    for (const line of lines) onEvent(JSON.parse(line));
  }
}
