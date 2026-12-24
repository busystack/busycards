# BusyCards

Source: [busystack/busycards](https://github.com/busystack/busycards), branch `v0.0.1`.

Standalone Linux contacts application consuming busystack_contacts, busystack_dav and busystack_graph in production paths. Google People personal contacts, Microsoft personal contacts/folders and generic CardDAV/Nextcloud address books use a private encrypted SQLCipher directory. No other BusyStack application, shared database or daemon is required.

The ordinary empty shell opens without an onboarding wizard. Add sources in Settings; configure BusyCards-owned Google Desktop and Microsoft public-client registrations there. Lookup-only connections request read scopes; editing requests contacts write scopes. Generic CardDAV accepts its HTTPS server, DAV login identity and app password. Nextcloud uses system-browser Login Flow v2 and the returned loginName/server, then CardDAV discovery. Credentials and the database key use OS Secret Service under BusyCards' own profile/account namespaces.

Browse/search cached contacts, switch sources, view full details/preserved source data, create/edit/clear/delete, manage actual groups/folders/address books, and change supported photos. Pending changes show base/local/remote and unknown outcomes. Editors autosave drafts and guard close/cancel/save. Native file dialogs provide bounded vCard import previews, destination selection and explicit conversion-loss consent. Multi-selection delete/export is confirmed and operations report per-item outcomes. CardDAV same-format export retains the original resource.

Linux presentation and native host were adapted directly from BusyMax: Flutter/Yaru inside one GTK/libhandy application window, one engine and direct FlView, with Flutter-owned full-height sidebar/header geometry. Fonts, contrast, window-button order, symbolic icons, native search styling, modal keyboard isolation and close decisions use the copied implementations. Rendered side-by-side acceptance remains a separate gate; source similarity is not proof of visual parity.

The source archive contains a standalone `busycards/` directory and its
committed Pub lockfile. Use Flutter 3.50.1 / Dart 3.14.0, Temurin Java 25.0.1,
Maven 3.10.0 (the project wrapper), clang/CMake/Ninja/pkg-config, GTK 3/libhandy/
libsecret development libraries, Python 3, and a Linux display with Secret
Service. The Microsoft helper bundles its own Java runtime.

```sh
python3 tool/verify.py --flutter /path/to/flutter/bin/flutter
python3 tool/package.py --flutter /path/to/flutter/bin/flutter
```

The verifier resolves locked Git releases through Pub and tests the resolved
library commits in temporary copies. It writes evidence under
`validation/commands` and checks the helper, native integration, encrypted
storage, Linux builds and public library APIs. Use `package.py --release-only`
when packaging a qualified source archive extraction.

For local library development, create an ignored `pubspec_overrides.yaml` in
the application checkout. Keep the overrides from `pubspec.yaml` in the local
file alongside the libraries you are editing:

```yaml
dependency_overrides:
  yaru_window: 0.2.2
  busystack_contacts:
    path: /path/to/busystack_contacts
```

Use ordinary `flutter pub get` while working with overrides. Remove the override
file and restore the committed lockfile before running locked verification.

For the supplied portable dependency-input bundle, extract it separately, then:

```
python3 tool/prepare_offline.py /path/to/extracted/inputs
export PUB_CACHE="$PWD/validation/pub-cache"
export BUSYCARDS_MAVEN_REPOSITORY="$PWD/validation/helper-maven-repository"
python3 tool/verify.py --offline --flutter /path/to/flutter/bin/flutter
```

Inputs include the locked Git tags and objects, the required public Pub and Maven
artifacts, and the SQLCipher binary matching sqlite3 3.6.0's embedded SHA-256.
Restore the bundle into an empty Pub cache. They contain no application store or credentials. Connected builds fetch the same locked public versions and native artifact without this bundle or a developer's private cache. See [provenance](docs/implementation/build-provenance.md).

Run a relocatable release from its extracted directory with `./busycards`. It does not install itself or register URI handlers. Desktop/AppStream/icon metadata are included for a future owner-approved install. `BUSYCARDS_PROFILE` selects a separate absolute application profile; default is BusyCards' own XDG data directory. Do not point it at another app's profile. Closing/disabling/removing connections never revokes consent for another application.

Evidence and precise remaining gates: [Milestone 1 report](docs/implementation/milestone-1-report.md), [provider references](docs/implementation/provider-references.md), [read-only audit](docs/implementation/read-only-verification.md), [Milestone 2 handoff](docs/implementation/milestone-2-integration.md). These reports record the earlier milestone evidence, including the live provider gates.

Apache-2.0, with BusyStack donor attributions in NOTICE; third-party licenses and the derived suite-style BusyCards icon are documented in [licenses](docs/implementation/licenses.md).

Dependency verification uses `python3 tool/verify_upstream_packages.py` after
locked package resolution. It checks the approved Flutter/Dart source revision,
complete Dart SDK and present desktop/compiler cache files against official
publisher identities, and restored package source against the checksum-derived
`tool/upstream_packages.json` inventory. It never repairs or modifies installed
software. Reviewed dependency/toolchain upgrades must update these publisher
identities; matching version strings alone do not establish unchanged source.
