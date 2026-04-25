# Backend Docs

This folder tracks backend progress and the current backend-only development workflow.

## Documents

- [Implementation Status](./IMPLEMENTATION_STATUS.md): what is done, partially done, and still missing against the original 15-step build order.
- [Backend Run and Test Guide](./BACKEND_RUN_AND_TEST_GUIDE.md): exact steps to install, run, validate, and test the backend without a frontend.
- [Frontend Integration Checklist](./FRONTEND_INTEGRATION_CHECKLIST.md): validated flow, remaining integration checks, and open product decisions for the frontend team.

## Current Focus

The current recommended development order is:

1. Integrate the frontend against the validated happy-path backend flow.
2. Add pytest coverage for routes and failure cases.
3. Harden the backend contract and deployment path after frontend integration starts.
