# Plan: Add JWT Authentication

## Goal
Add JWT authentication to the API.

## Approach
We will add JWT tokens. Users will log in and get a token. The token will be checked on each request.

## Steps
1. Install jsonwebtoken
2. Add a /login endpoint that returns a token
3. Add middleware to check the token

## Risks
- Tokens could be stolen

## Open Questions
None
