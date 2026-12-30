# Backend instructions

Use these rules with the [root instructions](../AGENTS.md). See the
[current architecture](../specs/architecture/overview.md) for the actual
Flask boundaries. Apply the following design rules as each workflow moves.

## Structure and boundaries

- Use explicit imports from the owning module or its public interface. Keep
  manual scripts outside application packages and service coverage.
- Use application construction as the composition root. Register handlers
  and middleware once. Use lifecycle hooks to open and close resources.
- Parse requests and map responses at the protocol boundary. Let the service
  own the work and its adapters construct external clients.
- Verify record ownership on the server for each action. Follow the
  [access contract](../specs/contracts/access.md). Check callers before
  changing a URL, form field, response key or redirect.
- Bind SQL parameters. Give one caller control of each transaction. Verify
  rollback, connection cleanup and the result of a repeated write.
- Document and use explicit paths for required resources. Keep one-use logic
  in place. Extract a helper for a reusable rule or meaningful duplication.
  Add abstractions that serve a current production responsibility.

## Configuration

- Separate public service settings, model catalogs, and deployment values.
  Use an example file to document runtime inputs. Keep secrets in the
  deployment environment.
- Name settings types by source or role. Let loaders select values and the
  settings schema validate them. Keep one schema per contract and reuse the
  same field definitions across loading and validation.
- Update the owning contract and only the affected settings files, environment
  examples, or deployment artifacts.

## AI workflows and services

- Check official framework or provider documentation when a change depends on
  it. Preserve the workflow, tracing, and failure contracts. Propose a design
  change before introducing a second workflow mechanism.
- Use structured output where available and validate model results against
  the output schema. Return an explicit error and omit output on model or
  validation failure.
- Classify errors as fatal or recoverable. Use explicit state to select the
  next step and end the workflow on fatal errors.
- Check deterministic prerequisites at startup. Probe external services at
  startup only when required. Set configurable limits for retries and tool
  calls.
- Keep candidate output separate from the last valid draft. Follow the
  [chat contract](../specs/contracts/chat.md) when a tool fails.

## Documentation

Keep setup in the README and non-obvious rationale in `DEV_NOTES.md`. Read the
nearest developer notes before changing architecture or provider wiring.
