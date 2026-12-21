/** vendored casu plug-in for discourse + discourse-preview: declares local facts only; casu declares policy/gates. generated 2026-12-20 from deploy-budget registry + repo listing (doctor debt batch); type is casu inference, correct it here if wrong. */
export default {
  "project": "discourse",
  "projects": [
    "discourse",
    "discourse-preview"
  ],
  "type": "service",
  "tier": "personal-canonical",
  "traits": [],
  "workpaths": [
    "doctor-core",
    "deploy-routes"
  ],
  "kb": [
    "deploy",
    "manifest",
    "vercel-exit"
  ],
  "doctorChecks": [
    "index",
    "docs",
    "tests",
    "plugin",
    "git-enrollment",
    "discord-git-logging"
  ],
  "locations": {
    "index": "index.md",
    "plugin": "casu-plugin.js",
    "readme": "README.md",
    "tests": "tests/"
  },
  "hosts": {
    "discourse": {
      "canonical": "api.casuconsulto.click",
      "preview": "discourse.preview.casuconsulto.click"
    },
    "discourse-preview": {
      "canonical": "api.casuconsulto.click",
      "preview": "discourse-preview.preview.casuconsulto.click"
    }
  },
  "channels": [
    "service"
  ],
  "preview_mode": "manual",
  "rollback": "casu deploy rollback <project> preview (previous known-good, new token); canonical: switch back / previous bundle (casu kb rollback)"
};
