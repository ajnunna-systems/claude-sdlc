---
description: Generate STRIDE-based threat model specifications for features or components
argument-hint: [component-or-feature-description]
allowed-tools: Write, Read, Glob, Grep, Task
---

<threat-model-command>
  <objective>
    Create a comprehensive threat model specification in .claude/specs/*.md using STRIDE methodology.
    Analyze the target component or feature for security threats, assess risk, and recommend mitigations.
  </objective>

  <documentation-structure>
    <directory path=".claude/specs/">Threat model specifications</directory>
    <directory path="docs/decisions/">Architecture Decision Records (ADRs)</directory>
    <directory path="docs/design/">Requirements and design documents</directory>
  </documentation-structure>

  <research-phase>
    <step number="1" name="initial-analysis">
      <action>Read README.md and architecture documentation</action>
      <action>Check docs/design/ for related requirements</action>
      <action>Review docs/decisions/ for relevant ADRs</action>
      <action>Check for CLAUDE.md or similar documentation</action>
      <action>Identify the target component or feature scope</action>
    </step>

    <step number="2" name="deep-codebase-analysis" importance="critical">
      <action>Launch Explore agent (subagent_type="Explore") for deep analysis of the target</action>
      <analysis>
        <item>Architecture patterns and component boundaries</item>
        <item>Data flows — what data enters, exits, and is stored</item>
        <item>Trust boundaries — where trust levels change</item>
        <item>Entry points — APIs, UI inputs, file uploads, webhooks, CLI arguments</item>
        <item>External dependencies — third-party services, databases, message queues</item>
        <item>Authentication and authorization mechanisms</item>
        <item>Cryptographic operations and key management</item>
      </analysis>
    </step>

    <step number="3" name="asset-identification">
      <action>Based on Explore agent findings, identify assets requiring protection</action>
      <targets>
        <target>User data and PII</target>
        <target>Credentials and secrets</target>
        <target>Business logic and intellectual property</target>
        <target>System availability and integrity</target>
        <target>Audit trails and logs</target>
      </targets>
    </step>
  </research-phase>

  <spec-format>
    <template format="markdown">
      # Threat Model: [component/feature name]

      ## Overview
      [1-2 paragraph description of the component/feature and its role in the system]

      ## Scope
      - **In scope**: [what this threat model covers]
      - **Out of scope**: [what is explicitly excluded]
      - **Analysis date**: [date]

      ## System Description

      ### Architecture
      [Describe the component architecture, key modules, and how they interact]

      ### Assets
      | Asset | Classification | Description |
      |-------|---------------|-------------|
      | [asset name] | [Confidential/Internal/Public] | [what it is and why it matters] |

      ### Trust Boundaries
      | Boundary | From | To | Data Crossing |
      |----------|------|-----|---------------|
      | [boundary name] | [lower trust zone] | [higher trust zone] | [what crosses] |

      ### Entry Points
      | Entry Point | Protocol | Authentication | Input Type |
      |------------|----------|----------------|------------|
      | [entry point] | [HTTP/gRPC/CLI/etc.] | [auth method or None] | [data format] |

      ### Data Flows
      [Text-based description of how data moves through the system]

      1. [Actor] sends [data] to [component] via [protocol]
      2. [Component] validates [what] and stores in [where]
      3. [Component] retrieves [data] from [store] and returns to [actor]

      ## Threat Enumeration (STRIDE)

      ### Spoofing
      | ID | Threat | Target | Likelihood | Impact | Risk |
      |----|--------|--------|------------|--------|------|
      | S1 | [threat description] | [what is spoofed] | [H/M/L] | [H/M/L] | [Critical/High/Med/Low] |

      **Existing controls**: [what currently mitigates this]
      **Gaps**: [what is missing]

      ### Tampering
      | ID | Threat | Target | Likelihood | Impact | Risk |
      |----|--------|--------|------------|--------|------|
      | T1 | [threat description] | [what is tampered] | [H/M/L] | [H/M/L] | [Critical/High/Med/Low] |

      **Existing controls**: [what currently mitigates this]
      **Gaps**: [what is missing]

      ### Repudiation
      | ID | Threat | Target | Likelihood | Impact | Risk |
      |----|--------|--------|------------|--------|------|
      | R1 | [threat description] | [what action is deniable] | [H/M/L] | [H/M/L] | [Critical/High/Med/Low] |

      **Existing controls**: [what currently mitigates this]
      **Gaps**: [what is missing]

      ### Information Disclosure
      | ID | Threat | Target | Likelihood | Impact | Risk |
      |----|--------|--------|------------|--------|------|
      | I1 | [threat description] | [what data is exposed] | [H/M/L] | [H/M/L] | [Critical/High/Med/Low] |

      **Existing controls**: [what currently mitigates this]
      **Gaps**: [what is missing]

      ### Denial of Service
      | ID | Threat | Target | Likelihood | Impact | Risk |
      |----|--------|--------|------------|--------|------|
      | D1 | [threat description] | [what is disrupted] | [H/M/L] | [H/M/L] | [Critical/High/Med/Low] |

      **Existing controls**: [what currently mitigates this]
      **Gaps**: [what is missing]

      ### Elevation of Privilege
      | ID | Threat | Target | Likelihood | Impact | Risk |
      |----|--------|--------|------------|--------|------|
      | E1 | [threat description] | [what privilege is gained] | [H/M/L] | [H/M/L] | [Critical/High/Med/Low] |

      **Existing controls**: [what currently mitigates this]
      **Gaps**: [what is missing]

      ## Risk Assessment

      ### Risk Matrix
      | Threat ID | Category | Risk Level | Existing Controls | Residual Risk |
      |-----------|----------|------------|-------------------|---------------|
      | [ID] | [STRIDE category] | [Critical/High/Med/Low] | [controls in place] | [risk after controls] |

      ### Risk Summary
      - **Critical**: [count] threats requiring immediate attention
      - **High**: [count] threats requiring near-term remediation
      - **Medium**: [count] threats to address in normal development
      - **Low**: [count] threats acceptable with monitoring

      ## Mitigations

      ### Existing Controls
      | Control | Mitigates | Effectiveness |
      |---------|-----------|---------------|
      | [control description] | [threat IDs] | [Strong/Moderate/Weak] |

      ### Recommended Controls
      | Priority | Control | Mitigates | Effort | Description |
      |----------|---------|-----------|--------|-------------|
      | P1 | [control name] | [threat IDs] | [S/M/L] | [what to implement] |
      | P2 | [control name] | [threat IDs] | [S/M/L] | [what to implement] |
      | P3 | [control name] | [threat IDs] | [S/M/L] | [what to implement] |

      ## Acceptance Criteria
      - [ ] All P1 mitigations implemented before release
      - [ ] All Critical and High risk threats have at least one control
      - [ ] Authentication required on all non-public entry points
      - [ ] Input validation on all entry points
      - [ ] Audit logging for security-relevant events
      - [ ] [Additional criteria specific to this component]

      ## Related Documentation
      ### Requirements
      - [Reference any related requirements from docs/design/]

      ### Architecture Decisions
      - [Reference any related ADRs from docs/decisions/]

      ## Notes
      [Assumptions, limitations, and areas requiring further investigation]

      ## Execution
      This threat model can inform security requirements for: `/feature` or `/implement`
    </template>
  </spec-format>

  <risk-calculation>
    <matrix>
      <row likelihood="High" impact="High">Critical</row>
      <row likelihood="High" impact="Medium">High</row>
      <row likelihood="High" impact="Low">Medium</row>
      <row likelihood="Medium" impact="High">High</row>
      <row likelihood="Medium" impact="Medium">Medium</row>
      <row likelihood="Medium" impact="Low">Low</row>
      <row likelihood="Low" impact="High">Medium</row>
      <row likelihood="Low" impact="Medium">Low</row>
      <row likelihood="Low" impact="Low">Low</row>
    </matrix>
  </risk-calculation>

  <instructions>
    <guideline>Create plan in .claude/specs/*.md using kebab-case naming (threat-model-[name])</guideline>
    <guideline importance="critical">Use Explore agent (subagent_type="Explore") for deep analysis of the target component</guideline>
    <guideline>Replace all placeholders with actual values from codebase analysis</guideline>
    <guideline>Be specific — reference actual code, endpoints, and data stores found in the codebase</guideline>
    <guideline>Assess existing controls honestly — note both strengths and gaps</guideline>
    <guideline>Prioritize mitigations by risk level and implementation effort</guideline>
    <guideline>Reference related docs in docs/design/ and docs/decisions/</guideline>
    <guideline>Focus on threats realistic for the component's deployment context</guideline>
  </instructions>

  <arguments>
    <variable>$ARGUMENTS</variable>
    <usage>
      <example>/threat_model webhook listener and event processing pipeline</example>
      <example>/threat_model user authentication and session management</example>
      <example>/threat_model API gateway and rate limiting</example>
    </usage>
  </arguments>
</threat-model-command>
