# Current-State Analysis

`router.tsx` statically imports the assistant, application, overview, policy
library, and all public views. As a result, code for routes a visitor has not
opened is eligible for the initial bundle. The operations page already uses a
React Router `lazy` route, and the policy graph itself uses `React.lazy`.

The frontend production build reports multiple chunks above the configured
500 kB warning threshold. Route-level splitting is a low-risk first step:
it preserves the route API while deferring page modules until navigation.

The public and workspace layouts remain eager because they are required to
render the persistent shell. Redirect-only routes remain synchronous because
they do not import page-level feature code.
