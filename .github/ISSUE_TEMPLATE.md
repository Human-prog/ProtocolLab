---
name: "Bug Report"
about: "Report a bug in ProtocolLab"
title: "BUG: <short description>"
labels: ["bug"]
assignees: ""

body:
  - type: markdown
    attributes:
      label: "Description"
    value: |
      **Summary**: Short summary of the problem.

  - type: textarea
    attributes:
      label: "Description"
    value: |
      Please describe the problem in detail. Include steps to reproduce, expected behavior, and actual behavior. Attach logs, screenshots, or error messages if applicable.

  - type: textarea
    attributes:
      label: "Environment"
    value: |
      - OS: 
      - Node.js version: 
      - Python version: 
      - Other relevant environment details:

  - type: textarea
    attributes:
      label: "Steps to Reproduce"
    value: |
      1. 
      2. 
      3. 

  - type: textarea
    attributes:
      label: "Possible Root Cause"
    value: |
      What do you think might be causing this issue?

  - type: checkboxes
    attributes:
      label: "Checklist"
    value:
      - [ ] I have opened this issue because I believe it is a **bug** and not a question or suggestion.