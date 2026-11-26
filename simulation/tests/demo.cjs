const assert = require('node:assert/strict');
const {stories, target, assess} = require('../dist/demo-engine.js');
assert.equal(target.outcome, 'unknown');
assert.equal(assess(stories.normal.events).history, false);
assert.equal(assess(stories.retry.events).history, false);
assert.equal(assess(stories.suspicious.events).history, true);
const changed = [...stories.retry.events].reverse();
assert.equal(assess(changed).failures, assess(stories.retry.events).failures);
assert.equal(assess(changed).history, true);
assert.equal(assess(changed).lstm, true);
for (const story of Object.values(stories)) {
  assert.equal(assess(story.events).current, false);
  assert.equal(story.events.length, 4);
}
console.log('PASS: three story decisions, fixed target, order change with invariant counts, both history models receive order.');
