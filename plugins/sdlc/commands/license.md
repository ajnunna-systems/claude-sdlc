---
description: Scan dependency licenses for compatibility and compliance risks
allowed-tools: Bash, Read, Glob, Grep
---

<license-command>
  <objective>
    Analyze all project dependencies for license compliance.
    Detect the project's own license, classify dependency licenses, check compatibility,
    and produce a structured compliance report.
  </objective>

  <phase number="1" name="project-license-detection">
    <step number="1" name="find-project-license">
      <action>Detect the project's own license</action>
      <sources>
        <source>LICENSE or LICENSE.md file in repo root</source>
        <source>"license" field in package.json</source>
        <source>"license" field in pyproject.toml [project] section</source>
        <source>"license" field in Cargo.toml [package] section</source>
        <source>"licenses" in pom.xml</source>
      </sources>
      <output>Project license name and SPDX identifier</output>
    </step>
  </phase>

  <phase number="2" name="dependency-enumeration">
    <step number="1" name="detect-ecosystems">
      <action>Identify package ecosystems (same detection as /audit)</action>
    </step>

    <step number="2" name="extract-dependency-licenses">
      <action>Read manifests and lockfiles to enumerate dependencies and their licenses</action>
      <methods>
        <method ecosystem="npm">
          <primary>npm ls --all --json (if available)</primary>
          <fallback>Parse package-lock.json for dependencies, cross-reference package.json license fields</fallback>
        </method>
        <method ecosystem="python">
          <primary>pip-licenses --format=json (if available)</primary>
          <fallback>Parse pyproject.toml/requirements.txt, check PyPI classifiers</fallback>
        </method>
        <method ecosystem="go">
          <primary>go-licenses check ./... (if available)</primary>
          <fallback>Parse go.mod, check LICENSE files in module cache or source</fallback>
        </method>
        <method ecosystem="rust">
          <primary>cargo-license (if available)</primary>
          <fallback>Parse Cargo.toml and Cargo.lock license fields</fallback>
        </method>
        <method ecosystem="java">
          <fallback>Parse pom.xml dependency license declarations</fallback>
        </method>
      </methods>
      <graceful-fallback>If CLI tool not installed, note it and proceed with manual analysis</graceful-fallback>
    </step>
  </phase>

  <phase number="3" name="license-classification">
    <step number="1" name="categorize-licenses">
      <action>Classify each dependency license</action>
      <categories>
        <category name="Permissive" risk="Low">
          <licenses>MIT, BSD-2-Clause, BSD-3-Clause, Apache-2.0, ISC, Unlicense, CC0-1.0, 0BSD, Zlib</licenses>
          <description>Generally safe — allow commercial use, modification, distribution</description>
        </category>

        <category name="Weak Copyleft" risk="Medium">
          <licenses>LGPL-2.1, LGPL-3.0, MPL-2.0, EPL-2.0, CDDL-1.0</licenses>
          <description>Safe if used as a library — modifications to the library itself must be shared</description>
        </category>

        <category name="Strong Copyleft" risk="High">
          <licenses>GPL-2.0, GPL-3.0, AGPL-3.0</licenses>
          <description>Requires careful evaluation — may require releasing your code under the same license</description>
          <special-note license="AGPL-3.0">Triggers on network use — even SaaS must share source</special-note>
        </category>

        <category name="Non-Commercial / Restrictive" risk="High">
          <licenses>CC-BY-NC-*, SSPL, BSL, Elastic-2.0</licenses>
          <description>May block commercial use or have usage restrictions</description>
        </category>

        <category name="Unknown / No License" risk="Critical">
          <description>No declared license — all rights reserved by default under copyright law</description>
        </category>
      </categories>
    </step>
  </phase>

  <phase number="4" name="compatibility-check">
    <step number="1" name="check-compatibility">
      <action>Check license compatibility based on project's own license</action>
      <rules>
        <rule name="GPL in permissive project">
          <condition>Project uses MIT/BSD/Apache AND dependency uses GPL</condition>
          <finding>FAIL — GPL dependency in permissive project may require relicensing</finding>
          <severity>High</severity>
        </rule>

        <rule name="AGPL in non-AGPL project">
          <condition>Project is not AGPL AND dependency uses AGPL</condition>
          <finding>FAIL — AGPL requires source distribution even for network use</finding>
          <severity>Critical</severity>
        </rule>

        <rule name="Apache-2.0 with GPL-2.0">
          <condition>Dependency uses Apache-2.0 AND project uses GPL-2.0 (not GPL-3.0)</condition>
          <finding>WARN — Apache-2.0 has patent clause incompatible with GPL-2.0</finding>
          <severity>Medium</severity>
        </rule>

        <rule name="No license declared">
          <condition>Dependency has no declared license</condition>
          <finding>FAIL — No license means all rights reserved</finding>
          <severity>Critical</severity>
        </rule>

        <rule name="Non-commercial in commercial project">
          <condition>Dependency uses NC/non-commercial license</condition>
          <finding>FAIL — Cannot use in commercial project</finding>
          <severity>High</severity>
        </rule>

        <rule name="Weak copyleft as library">
          <condition>Dependency uses LGPL/MPL AND is used as a library (not modified)</condition>
          <finding>PASS — Weak copyleft is safe when used unmodified as a library</finding>
          <severity>Info</severity>
        </rule>
      </rules>
    </step>

    <step number="2" name="dev-vs-production">
      <action>Separate dev-only dependencies from production dependencies</action>
      <note>Dev dependencies (test frameworks, linters) have lower compliance risk since they are not distributed</note>
    </step>
  </phase>

  <phase number="5" name="report-generation">
    <report-format>
      <section name="Summary">
        <item>Project license</item>
        <item>Total dependencies scanned</item>
        <item>License distribution (count per category)</item>
        <item>Overall compliance status (PASS / WARN / FAIL)</item>
      </section>

      <section name="License Distribution">
        <format>Table with: License, Category, Count, Risk Level</format>
        <grouping>Group by category (Permissive, Weak Copyleft, Strong Copyleft, etc.)</grouping>
      </section>

      <section name="Compatibility Findings">
        <format>Table with: Package, License, Issue, Severity, Recommendation</format>
        <grouping>Group by severity (Critical first)</grouping>
      </section>

      <section name="Unknown Licenses">
        <format>Table with: Package, Version, Declared License (if any), Source URL</format>
        <action>Each requires manual review</action>
      </section>

      <section name="Recommendations">
        <priority-levels>
          <level name="Critical">Replace immediately — incompatible or no license</level>
          <level name="High">Evaluate and resolve — potential incompatibility</level>
          <level name="Medium">Monitor — conditional compatibility</level>
          <level name="Low">Informational — compliant but worth noting</level>
        </priority-levels>
      </section>
    </report-format>
  </phase>

  <instructions>
    <guideline>Detect ecosystem automatically — do not ask the user</guideline>
    <guideline>Always distinguish between production and dev-only dependencies</guideline>
    <guideline>Gracefully handle missing CLI license tools — fall back to manifest analysis</guideline>
    <guideline>Use SPDX identifiers when possible for license names</guideline>
    <guideline>Be specific about which compatibility rule triggered each finding</guideline>
    <guideline>Note when a license determination is uncertain and recommend manual review</guideline>
  </instructions>

  <error-handling>
    <scenario name="no-dependencies">
      <action>Report that no package manifests were found</action>
    </scenario>

    <scenario name="license-tool-missing">
      <action>Note which tool is unavailable</action>
      <action>Proceed with manual manifest and lockfile analysis</action>
      <action>Recommend installing the license tool</action>
    </scenario>

    <scenario name="ambiguous-license">
      <action>Flag as "Unknown — requires manual review"</action>
      <action>Include any partial license text or classifiers found</action>
    </scenario>
  </error-handling>

  <arguments>
    <variable>$ARGUMENTS</variable>
    <usage>
      <example>/license</example>
    </usage>
  </arguments>
</license-command>
