# Stash MRS rules

Automatically converts public [Repcz/Tool](https://github.com/Repcz/Tool) X branch Proxy and Reject rules for Stash. Original author: Repcz; MIT license copied to `rules/LICENSE`.

Each list is split into an ASCII domain MRS file and a classical extra list (including non-ASCII domains, keywords, IP rules and other rules, retaining parameters). Keep both rules adjacent with the same policy, at their original position. DNS side effects across engines may differ. No personal subscriptions are stored here.

Scheduled daily at 04:23 China Standard Time, on workflow changes, and manually. Publication only follows successful compilation and validation.

## Merged Stash rule blocks

Four ordered, exact-deduplicated classical lists are generated from the same upstream commit as the legacy MRS files. Rule types and parameters (including no-resolve, IP-ASN and PROCESS-NAME) are preserved. Legacy files and manifest remain compatible.

| File | Sources | Position |
| --- | --- | --- |
| Direct-Lan.list | Direct, Lan | before Reject |
| Apple.list | AppleCN, AppleServers | after AI and Crypto |
| Proxy-First.list | Github, Microsoft, YouTube, Twitter, Telegram, Steam, PrimeVideo, TikTok | before Spotify |
| Proxy-Second.list | Google, OneDrive, Epic, Emby, Bahamut, Netflix, Disney, HBO | after Spotify, before Proxy MRS |

Use behavior classical, format text. Keep AI, Crypto, Spotify and legacy Proxy/Reject pairs at their original positions. Optional Direct-Lan.mrs + Direct-Lan-extra.list and Apple.mrs + Apple-extra.list preserve each leading domain prefix; use both adjacent in place of the respective classical list, never additionally. Default classical variants minimize provider count. See rules/merged-manifest.json. Failed downloads, validation or conversion prevent publication. No subscriptions or credentials are included.
