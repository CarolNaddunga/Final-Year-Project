(function (root) {
  const event = (name, service, code, outcome) => ({ name, service, code, outcome });
  const failed = () => event('Sign-in failed', 'Accounts', 'POST /login', 'failed');
  const success = () => event('Sign-in succeeded', 'Accounts', 'POST /login', 'success');
  const stories = {
    normal: { name: 'Amina', avatar: 'A', description: 'Amina browses a bag and checks her basket before signing in.', truth: 'Amina is a legitimate shopper in this fictional story.', events: [event('Browse bags', 'Products', 'GET /products', 'success'), event('Open basket', 'Products', 'GET /basket', 'success'), event('Compare a bag', 'Products', 'GET /products/{id}', 'success'), event('Open sign-in page', 'Accounts', 'GET /login', 'success')] },
    retry: { name: 'Brian', avatar: 'B', description: 'Brian has forgotten his password. He tries twice, then successfully signs in and checks his basket.', truth: 'Brian is a legitimate customer in this fictional story. A false alarm would interrupt his shopping.', events: [failed(), failed(), success(), event('Open basket', 'Products', 'GET /basket', 'success')] },
    suspicious: { name: 'Automated visitor', avatar: '?', description: 'An automated visitor repeats unsuccessful sign-in attempts, then sends another sign-in request.', truth: 'The narrator identifies automated abuse in this fictional story. In deployment, an alert would require investigation.', events: [failed(), failed(), failed(), failed()] }
  };
  const target = event('Another sign-in request', 'Accounts', 'POST /login', 'unknown');
  function assess(events) {
    const failures = events.filter(e => e.outcome === 'failed').length;
    let unresolved = 0;
    const memory = events.map(e => {
      if (e.service === 'Accounts' && e.outcome === 'failed') unresolved++;
      if (e.service === 'Accounts' && e.outcome === 'success' && e.code === 'POST /login') unresolved = 0;
      return unresolved;
    });
    // Explicit teaching rules, not trained RF/LSTM inference or calibrated scores.
    const review = unresolved >= 2;
    return { failures, unresolved, memory, current: false, history: review, lstm: review };
  }
  const api = { stories, target, assess };
  root.CarolDemo = api;
  if (typeof module !== 'undefined') module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);
