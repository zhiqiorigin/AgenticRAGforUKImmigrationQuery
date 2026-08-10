# Plan

1. Replace static page imports with small route-module loaders that return the
   existing named component as the lazy route `Component`.
2. Apply the loaders to public secondary pages and workspace feature pages;
   keep landing as an explicit lazy route too, so the route module is isolated
   from the application entry bundle.
3. Preserve redirects and layout/error-boundary ownership.
4. Run the frontend build, inspect output, and then smoke-test direct URLs.
