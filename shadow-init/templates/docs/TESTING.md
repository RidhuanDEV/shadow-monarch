# Testing — {{PROJECT}}

> Created by shadow-init. Replace every `TODO(shadow-init)` with facts taken from the code, configuration and existing documents; write `Not verified:` for anything that cannot be confirmed and `Open question:` for decisions not yet made. Keep this file current as described under **Documentation** in `AGENTS.md`.

## 1. Strategy
> TODO(shadow-init): which layers are unit, integration and end-to-end tested, and what is not tested yet.

## 2. Tools
{{TEST_TOOLS}}

## 3. Commands
{{TEST_COMMANDS}}

## 4. Test data and environments
> TODO(shadow-init): fixtures, factories, test databases or containers.

## 5. Continuous integration
{{CI}}

## 6. Rules
- New features ship with tests; bug fixes ship with a regression test.
- Tests must not depend on order, the network or the current time unless that is what they test.
