# Security Notes — UniLink v1.1

These commands are intended to run from `server/`. The clean-output rules below
describe the expected audit result; review any new match rather than assuming it
is safe.

## Code audit

### Cloudinary URL/signature helpers are centralized

```bash
grep -RInE 'cloudinary\.utils|cloudinary_url' app --include='*.py' \
  | grep -v 'app/services/cloudinary_service.py'
```

Clean output: no lines. All SDK signing, signed delivery URL construction, and
upload URL construction live in `app/services/cloudinary_service.py`.

```bash
grep -RInE 'res\.cloudinary\.com|cloudinary\.com/' app --include='*.py' \
  | grep -v 'app/services/cloudinary_service.py'
```

Clean output: no lines. This catches URL literals or string-built Cloudinary
hosts outside the service module.

### No photo id in response dictionaries

```bash
grep -RInE '"photo_public_id"[[:space:]]*:' app/routes --include='*.py'
```

Clean output: no lines. The raw ID is retained internally in the database and
used only to construct the match-gated signed URL; `/me`, browse, matches and
photo confirmation do not return it.

### SQL interpolation

```bash
rg -n 'f["\x27]' app --glob '*.py'
```

This broad search also finds non-SQL f-strings. The SQL-building matches are
`app/auth/decorators.py` (query inserts the shared completeness predicate),
`app/routes/browse.py` (same predicate), and `app/db/users.py` (the helper
builds fixed predicates from the allowlisted alias and field tuple; profile
`UPDATE` SET columns come from a hard-coded allowlist). The current clean audit
has no request-supplied SQL fragments: all request values remain bound
parameters (`%s`/named parameters), never SQL text. Review every new match.

### Request body/query identity audit

```bash
grep -RInE 'request\.(json|get_json|args)' app/routes --include='*.py'
```

Review each result. Acting identity always comes from `g.user_id`/`g.user` set
by `require_auth`. Request-provided identifiers are target/resource identifiers:
`to_user_id` (like), `blocked_id` (block), `reported_id` (report), `public_id`
(photo confirmation, constrained to the caller's exact folder), `keyword_ids`
(catalogue choices), `match_id` (unmatch body or match path), and admin target
IDs (`report_id`, `user_id`). `/admin/reports` accepts a status filter. Telegram
login consumes signed Telegram `initData`; the local development login accepts
only fixed configured test accounts. None of these selects the acting user.

### Ownership and authorization checks

`require_auth` reloads the current user's account status and profile-complete
state on each request. Browse uses the caller's database gender, applies the
shared profile-completeness predicate, excludes safety/match relationships,
and returns only shared keyword names. Match profile access checks active match
membership on every request before building a signed photo URL.

The photo-confirm regex is the ownership control: the client supplies the ID,
so the route requires a full match of the authenticated user's exact folder
plus a restricted asset-name alphabet before asking Cloudinary to verify it.
This prevents claiming another account's existing asset or injecting path
segments such as `..`.

## Photos

The profile picture MUST be captured from the live camera, using `getUserMedia()`
in the browser or an `<input type="file" capture="user">` camera-capture
fallback on mobile. A separate match photo is selected from the user's device.
The server receives image bytes and cannot distinguish live capture from file
selection. Purpose-specific signed folders prevent one photo type being
confirmed as the other.

Known, tracked limitations (not solved problems):

- A photo of a photo or printed picture can be captured.
- Someone else can take the selfie for the account holder.
- There is no server-side file-size limit; configure upload limits in Cloudinary.
- There is no content moderation.
- Signed photo URLs do not expire. A URL saved before an unmatch keeps working
  while the asset remains available. Expiring delivery requires Cloudinary
  token-based authentication and short-lived access tokens; this is a documented
  v1.1 limit.

The signature locks direct uploads to `unilink/users/<authenticated-user-id>`
and signs the authenticated type, timestamp, and allowed formats. The client
must send `file`, `api_key`, `timestamp`, `signature`, `folder`, `type`, and
`allowed_formats` as multipart form fields with the returned values. Changing a
signed value invalidates the signature. The API secret never leaves the server.

## Profile completeness

The single shared definition in `app/db/users.py` requires nickname, gender,
real name, department, photo, and at least five selected keywords. Telegram
login, `/me`, and browse all use this definition; adding another requirement
there keeps those checks aligned.
