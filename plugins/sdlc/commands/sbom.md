---
description: Generate a Software Bill of Materials (SBOM) for the project
allowed-tools: Bash, Read, Glob, Grep, Write
---

<sbom-command>
  <objective>
    Generate a comprehensive Software Bill of Materials (SBOM) that inventories all project components,
    dependencies, and their metadata. Output a structured report to .claude/specs/sbom-{project-name}.md
    and optionally attempt machine-readable format generation.
  </objective>

  <phase number="1" name="project-metadata">
    <step number="1" name="identify-project">
      <action>Extract project metadata from manifest files</action>
      <extract>
        <item>Project name</item>
        <item>Version</item>
        <item>Description</item>
        <item>License</item>
        <item>Repository URL</item>
        <item>Authors/maintainers</item>
      </extract>
      <sources>
        <source>package.json (name, version, description, license, repository)</source>
        <source>pyproject.toml [project] (name, version, description, license, urls)</source>
        <source>Cargo.toml [package] (name, version, description, license, repository)</source>
        <source>go.mod (module path)</source>
        <source>pom.xml (groupId, artifactId, version, name, description, licenses)</source>
      </sources>
    </step>

    <step number="2" name="detect-ecosystems">
      <action>Identify all package ecosystems present in the project</action>
      <note>A project may have multiple ecosystems (e.g., Python backend + JavaScript frontend)</note>
    </step>
  </phase>

  <phase number="2" name="dependency-enumeration">
    <step number="1" name="direct-dependencies">
      <action>Extract all direct dependencies from manifests</action>
      <per-dependency>
        <field>Name</field>
        <field>Version constraint (from manifest)</field>
        <field>Resolved version (from lockfile)</field>
        <field>Ecosystem (npm, pypi, crates.io, etc.)</field>
        <field>Scope (runtime vs dev)</field>
      </per-dependency>
    </step>

    <step number="2" name="transitive-dependencies">
      <action>Extract transitive dependencies from lockfiles</action>
      <sources>
        <source>package-lock.json / yarn.lock / pnpm-lock.yaml</source>
        <source>uv.lock / poetry.lock / Pipfile.lock</source>
        <source>go.sum</source>
        <source>Cargo.lock</source>
      </sources>
      <per-dependency>
        <field>Name</field>
        <field>Resolved version</field>
        <field>Ecosystem</field>
        <field>Parent (what depends on it)</field>
      </per-dependency>
    </step>

    <step number="3" name="internal-modules">
      <action>Identify internal packages/modules within the project</action>
      <detect>
        <item>Python packages (directories with __init__.py)</item>
        <item>Go packages (directories with .go files)</item>
        <item>Workspace packages (npm workspaces, cargo workspaces)</item>
        <item>Multi-module projects (Maven modules, Gradle subprojects)</item>
      </detect>
    </step>

    <step number="4" name="build-tools">
      <action>Identify build tools and development infrastructure</action>
      <detect>
        <item>Build systems (webpack, vite, esbuild, setuptools, hatchling, maturin)</item>
        <item>Linters and formatters (eslint, ruff, prettier, clippy)</item>
        <item>Test frameworks (pytest, jest, cargo test)</item>
        <item>CI/CD tools referenced in configs</item>
      </detect>
    </step>
  </phase>

  <phase number="3" name="component-enrichment">
    <step number="1" name="license-detection">
      <action>Determine license for each component where possible</action>
      <sources>
        <source>License field in lockfile or manifest</source>
        <source>SPDX expression in package metadata</source>
      </sources>
      <note>Mark as "Unknown" if not determinable — do not guess</note>
    </step>

    <step number="2" name="source-urls">
      <action>Extract source repository URLs where available</action>
      <sources>
        <source>repository field in package.json / Cargo.toml</source>
        <source>Homepage or project URLs in pyproject.toml</source>
        <source>Module path in go.mod</source>
      </sources>
    </step>

    <step number="3" name="integrity-hashes">
      <action>Extract integrity/checksum hashes from lockfiles</action>
      <note>These provide supply chain verification</note>
    </step>
  </phase>

  <phase number="4" name="report-generation">
    <action>Write SBOM report to .claude/specs/sbom-{project-name}.md</action>

    <report-format>
      <template format="markdown">
        # Software Bill of Materials: [project-name]

        ## Document Metadata
        - **Generated**: [date]
        - **Tool**: Claude Code /sbom command
        - **Format**: Human-readable Markdown (see machine-readable section below)

        ## Project Information
        | Field | Value |
        |-------|-------|
        | Name | [project name] |
        | Version | [version] |
        | License | [SPDX identifier] |
        | Repository | [URL] |
        | Description | [description] |

        ## Summary Statistics
        | Metric | Count |
        |--------|-------|
        | Package Ecosystems | [count] |
        | Direct Dependencies (runtime) | [count] |
        | Direct Dependencies (dev) | [count] |
        | Transitive Dependencies | [count] |
        | Internal Modules | [count] |
        | **Total Components** | **[count]** |

        ## License Distribution
        | License | Count | Category |
        |---------|-------|----------|
        | [license] | [count] | [Permissive/Copyleft/Unknown] |

        ## Component Inventory

        ### Runtime Dependencies
        | Package | Version | Ecosystem | License | Source |
        |---------|---------|-----------|---------|--------|
        | [name] | [version] | [ecosystem] | [license] | [URL] |

        ### Development Dependencies
        | Package | Version | Ecosystem | License | Source |
        |---------|---------|-----------|---------|--------|
        | [name] | [version] | [ecosystem] | [license] | [URL] |

        ### Transitive Dependencies
        | Package | Version | Ecosystem | License | Required By |
        |---------|---------|-----------|---------|-------------|
        | [name] | [version] | [ecosystem] | [license] | [parent package] |

        ### Internal Modules
        | Module | Path | Description |
        |--------|------|-------------|
        | [name] | [path] | [purpose] |

        ### Build Tools
        | Tool | Version | Purpose |
        |------|---------|---------|
        | [name] | [version] | [what it does] |

        ## Dependency Tree
        ```
        [project-name]@[version]
        ├── [dep-1]@[version]
        │   ├── [transitive-1]@[version]
        │   └── [transitive-2]@[version]
        └── [dep-2]@[version]
        ```
        [Show top-level tree only — full tree in lockfile]

        ## NTIA Minimum Elements Coverage
        | Element | Status | Notes |
        |---------|--------|-------|
        | Supplier Name | [Yes/Partial/No] | [details] |
        | Component Name | [Yes] | All components named |
        | Version | [Yes/Partial] | [details] |
        | Unique Identifier | [Yes/Partial/No] | [PURL, CPE, or ecosystem-specific] |
        | Dependency Relationship | [Yes/Partial] | [direct vs transitive tracked] |
        | Author of SBOM | [Yes] | Claude Code /sbom |
        | Timestamp | [Yes] | [generation date] |

        ## Machine-Readable Formats
        [Notes on CycloneDX/SPDX CLI availability and generation]

        ## Notes
        [Any limitations, assumptions, or areas requiring manual verification]
      </template>
    </report-format>
  </phase>

  <phase number="5" name="machine-readable-output">
    <condition>Optional — attempt only if tools are available</condition>
    <step number="1" name="check-tools">
      <action>Check for CycloneDX or SPDX CLI tools</action>
      <tools>
        <tool>cyclonedx-bom (Python), @cyclonedx/cyclonedx-npm (npm), cyclonedx-gomod (Go)</tool>
        <tool>spdx-sbom-generator</tool>
        <tool>syft (universal)</tool>
      </tools>
    </step>

    <step number="2" name="generate-if-available">
      <action>If a tool is found, generate machine-readable SBOM</action>
      <output>Note the generated file path in the markdown report</output>
      <fallback>If no tool found, note recommendation to install one for CI/CD integration</fallback>
    </step>
  </phase>

  <instructions>
    <guideline>Detect all ecosystems automatically — do not ask the user</guideline>
    <guideline>Always write output to .claude/specs/sbom-{project-name}.md</guideline>
    <guideline>Distinguish runtime, dev, and transitive dependencies clearly</guideline>
    <guideline>Use SPDX license identifiers where possible</guideline>
    <guideline>Include integrity hashes when available in lockfiles</guideline>
    <guideline>Keep the dependency tree summary concise — full trees belong in lockfiles</guideline>
    <guideline>Note NTIA minimum element coverage for regulatory awareness</guideline>
    <guideline>Do not fabricate license or version information — mark unknowns clearly</guideline>
  </instructions>

  <error-handling>
    <scenario name="no-manifests">
      <action>Report that no package manifests were found</action>
      <action>List internal modules and build tools only</action>
    </scenario>

    <scenario name="no-lockfile">
      <action>Use manifest versions (note they may not reflect installed versions)</action>
      <action>Flag that transitive dependencies cannot be determined without a lockfile</action>
      <action>Recommend generating and committing a lockfile</action>
    </scenario>

    <scenario name="multiple-ecosystems">
      <action>Process each ecosystem separately</action>
      <action>Combine into a single unified report</action>
    </scenario>
  </error-handling>

  <arguments>
    <variable>$ARGUMENTS</variable>
    <usage>
      <example>/sbom</example>
    </usage>
  </arguments>
</sbom-command>
