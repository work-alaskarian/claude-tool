# SSH MCP Server - Changelog

All notable changes to the SSH MCP Server project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Planned
- SSH key authentication support
- Encrypted credential storage
- Connection pooling
- Async/await support
- Multi-server batch operations
- Enhanced audit logging
- Known hosts file verification

---

## [1.0.0] - 2025-03-10

### Added
- Initial stable release of SSH MCP Server
- 8 MCP tools for Claude Desktop/CLI integration:
  - `ssh_execute` - Execute commands on remote servers
  - `ssh_gpu_status` - Query GPU information via nvidia-smi
  - `ssh_system_info` - Get system metrics (hostname, CPU, RAM, disk)
  - `ssh_mkdir` - Create directories with parent support
  - `ssh_list_files` - List directory contents
  - `ssh_upload_file` - Upload files via SFTP
  - `ssh_download_file` - Download files via SFTP
  - `ssh_rsync_sync` - Sync directories using rsync
- Multiple CLI interfaces:
  - `ssh_cli.py` - Full-featured CLI with Click
  - `ssh.py` - Quick command interface
  - `shell.py` - Interactive shell
  - `keep.py` - Persistent connection with auto-reconnect
  - `session.py` - Tmux-based session persistence
- Configuration management with YAML storage
- Pydantic models for structured output
- Comprehensive test suite
- Claude Desktop integration scripts
- Complete documentation suite

### Security
- Password authentication (plain text storage)
- Paramiko SSH protocol implementation
- Basic error handling and sanitization

### Documentation
- Main README with quick start guide
- Architecture documentation
- API reference for all tools
- Configuration guide
- Security best practices
- Troubleshooting guide
- Migration guide
- Contributing guidelines
- Changelog and versioning strategy

### Known Limitations
- Passwords stored in plain text
- No host key verification (AutoAddPolicy)
- No SSH key authentication
- No connection pooling
- Synchronous operations only
- No client-side audit logging

---

## [0.3.0-beta] - 2025-03-08

### Added
- rsync synchronization support
- Enhanced error handling
- File transfer testing

### Changed
- Improved connection management
- Better timeout handling

### Fixed
- File transfer permission issues
- Unicode handling on Windows

---

## [0.2.0-beta] - 2025-03-05

### Added
- File upload and download functionality
- GPU status tool
- System information tool
- CLI tool for configuration management

### Changed
- Refactored SSH manager for better error handling
- Improved configuration file structure

### Fixed
- Connection timeout issues
- Authentication error messages

---

## [0.1.0-alpha] - 2025-03-01

### Added
- Initial proof of concept
- Basic SSH command execution
- MCP server integration
- First 4 MCP tools
- Basic configuration management
- Initial test suite

### Known Issues
- Limited error handling
- No file operations
- Basic credential storage only

---

## Versioning Strategy

### Semantic Versioning

This project follows [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html):

**Format:** MAJOR.MINOR.PATCH

- **MAJOR:** Incompatible API changes
- **MINOR:** Backwards-compatible functionality additions
- **PATCH:** Backwards-compatible bug fixes

### Version Categories

#### Stable Releases (X.Y.Z)
- Production-ready
- Full testing completed
- Complete documentation
- Security reviewed

#### Beta Releases (X.Y.Z-beta)
- Feature complete
- Testing in progress
- May have bugs
- API mostly stable

#### Alpha Releases (X.Y.Z-alpha)
- Early development
- Experimental features
- Unstable API
- Not production-ready

### Release Process

#### 1. Development
- Features developed on feature branches
- Changes merged to `develop` branch
- Version incremented based on changes

#### 2. Pre-release
- Create release branch from `develop`
- Final testing and bug fixes
- Update documentation
- Create release candidate

#### 3. Release
- Tag release with version number
- Merge to `main` branch
- Build and distribute
- Update changelog

#### 4. Post-release
- Monitor for issues
- Create patch releases if needed
- Begin next development cycle

### Branching Strategy

```
main (stable releases)
  ↓
develop (integration branch)
  ↓
feature/* (feature development)
fix/* (bug fixes)
hotfix/* (emergency fixes)
```

### Release Cadence

- **Major releases:** Every 6-12 months
- **Minor releases:** Every 2-3 months
- **Patch releases:** As needed

### Compatibility Policy

#### MAJOR Version Changes
- Breaking changes to API
- Configuration format changes
- Migration guide provided
- Support for previous major version for 6 months

#### MINOR Version Changes
- New features added
- Backwards compatible
- Existing features maintained
- Optional migration for new features

#### PATCH Version Changes
- Bug fixes only
- Backwards compatible
- No API changes
- Safe to upgrade

### Deprecation Policy

#### Deprecation Notice Process

1. **Announce deprecation** in release notes
2. **Mark as deprecated** in code (3 releases prior)
3. **Provide alternative** implementation
4. **Remove in major version** after appropriate notice

#### Example Deprecation Timeline

```
v1.0.0: Feature released
v2.0.0: Feature deprecated (announcement)
v2.1.0: Deprecation warnings added
v2.2.0: Alternative feature promoted
v3.0.0: Old feature removed
```

### Changelog Format

Each release includes:

#### Added
- New features
- New functionality
- New tools or APIs

#### Changed
- Changes to existing functionality
- Backwards-compatible enhancements
- Performance improvements

#### Deprecated
- Features marked for removal
- Obsolete APIs

#### Removed
- Features removed in this release
- (Previously deprecated)

#### Fixed
- Bug fixes
- Issue resolutions

#### Security
- Security fixes
- Vulnerability patches
- Security improvements

#### Documentation
- Documentation updates
- New guides or tutorials

### Release Checklist

#### Pre-release
- [ ] All features implemented
- [ ] Tests passing
- [ ] Documentation updated
- [ ] Changelog updated
- [ ] Security review completed
- [ ] Performance testing done
- [ ] Breaking changes documented

#### Release
- [ ] Version number updated
- [ ] Release tag created
- [ ] Release notes published
- [ ] Documentation published
- [ ] Announcement sent

#### Post-release
- [ ] Monitor for issues
- [ ] Address critical bugs
- [ ] Gather user feedback
- [ ] Plan next release

### Version Numbers Explained

#### Examples:

- **1.0.0** → First stable release
- **1.1.0** → New features, backwards compatible
- **1.1.1** → Bug fix for 1.1.0
- **2.0.0** → Breaking changes, new major version

### Dependency Versioning

#### Production Dependencies
- Pin to specific versions
- Update only in MINOR releases
- Security updates in PATCH releases

#### Development Dependencies
- Allow flexible versions
- Update more frequently
- Test thoroughly before updates

### Communication

#### Release Announcements

- GitHub Releases
- Project README
- Mailing list (if available)
- Community channels

#### Upgrade Guides

- Detailed migration guides
- Breaking changes documented
- Step-by-step instructions
- Rollback procedures

### Maintenance Policy

#### Support Windows

| Version | Release Date | Maintenance Ends | Status |
|---------|--------------|------------------|--------|
| 3.x     | 2026-Q1      | 2027-Q1          | Current|
| 2.x     | 2025-Q3      | 2026-Q3          | Stable |
| 1.x     | 2025-Q1      | 2026-Q1          | Legacy |

### Future Release Plans

#### Version 2.0 (Planned: Q2 2025)
- SSH key authentication
- Encrypted credential storage
- Connection pooling
- Enhanced security features
- Breaking changes to configuration

#### Version 3.0 (Planned: Q4 2025)
- Async/await support
- Multi-server batch operations
- Advanced file operations
- Tunneling and port forwarding
- Performance optimizations

---

## Links

- [GitHub Repository](https://github.com/your-repo/ssh-remote-tool)
- [Issue Tracker](https://github.com/your-repo/ssh-remote-tool/issues)
- [Documentation](README.md)
- [Migration Guide](MIGRATION.md)

---

**Current Version:** 1.0.0
**Maintenance Status:** Active
**Next Release:** 1.1.0 (Q2 2025)

---

## Types of Changes

- **Added** for new features
- **Changed** for changes in existing functionality
- **Deprecated** for soon-to-be removed features
- **Removed** for now removed features
- **Fixed** for any bug fixes
- **Security** in case of vulnerabilities
