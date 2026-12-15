# UniLink v1.1 API notes for frontend

All listed endpoints except the Telegram login flow require the bearer token
used by the existing API. Send `Authorization: Bearer <token>`. Error examples
below show the JSON `error` value unless stated otherwise.
For every protected endpoint, a missing/invalid token returns `401 unauthorized`
and a banned account returns `403 account_disabled`.

## `POST /photo/upload-signature`

- Auth: required.
- Request body: `{"purpose":"profile"}` or `{"purpose":"account"}`.
- Success `200`: `signature`, `timestamp`, `api_key`, `cloud_name`, `folder`,
  `type`, `allowed_formats`, `upload_url`.
- Error: `401 unauthorized` when the token is absent or invalid.
- Upload directly to the returned `upload_url` using multipart form fields:
  `file` (the image bytes), `api_key`, `timestamp`, `signature`, `folder`,
  `type`, and `allowed_formats`. Copy each value exactly from the response.
  Uploads use a purpose-specific folder. The signature covers the upload parameters, so changing a signed value makes
  Cloudinary reject the request. The API secret is never sent to the client.

## `POST /photo/confirm`

- Auth: required.
- Request body: `{"purpose":"profile|account","public_id":"unilink/users/<your-user-id>/<purpose>/<asset-name>"}`.
- Success `200`: `{"photo_set":true}`. The server does not return the ID.
- Errors: `400 invalid_public_id` for invalid shape/length/owner folder;
  `400 photo_not_found` if Cloudinary has no authenticated asset;
  `401 unauthorized`.

## `GET /keywords`

- Auth: required.
- Request body: none.
- Success `200`: `{"categories":[{"category":"Arts & Creativity",
  "keywords":[{"id":1,"name":"..."}]}]}`. Categories and keyword names
  have stable alphabetical ordering; keyword objects contain only `id`/`name`.
- Errors: `401 unauthorized`.

## `POST /profile/keywords`

- Auth: required.
- Request body: `{"keyword_ids":[1,2,3,4,5]}` (5–10 integer IDs).
- Success `200`: `{"keyword_ids":[1,2,3,4,5]}` sorted ascending.
- Errors: `400 invalid_input` for malformed/non-integer input;
  `400 keyword_count_out_of_range` for fewer than 5 or more than 10;
  `400 duplicate_keyword_ids` for repeats;
  `400 unknown_keyword_id` if any ID is absent;
  `401 unauthorized`.

## `GET /me`

- Auth: required.
- Request body: none.
- Success `200`: own profile fields `nickname`, `gender`, `real_name`,
  `department`, `profile_complete`, `has_photo`, `has_account_photo`,
  `profile_photo_url`, `is_admin`, `keyword_ids`, and `keyword_count`. Photo
  IDs remain private; the profile URL is signed.
- Errors: `401 unauthorized`; `404 user_not_found` if the account row is gone.

## `GET /browse`

- Auth: required.
- Request body: none.
- Success `200`: array (maximum 20) of `{id,nickname,created_at,shared_count,
  shared_keywords}`. Shared names are alphabetically ordered. Only keywords
  common to the caller and candidate are returned.
- Errors: `400 complete_profile_first` until the caller has all required
  profile fields, a photo, and at least five keywords; `401 unauthorized`.

## `GET /match/<id>/profile`

- Auth: required; `<id>` is the match UUID.
- Request body: none.
- Success `200`: other participant's `nickname`, `gender`, `real_name`,
  `department`, signed `photo_url` (or `null`), and `i_shared_contact`. If both
  participants consented, response can also include `telegram_username`, or
  `contact_unavailable:true` if no username is available. Otherwise it has
  `has_shared_contact:false`. Raw `photo_public_id` is never returned.
- Errors: `400 invalid_input` for a malformed UUID; `401 unauthorized`;
  `404 not_found` if the match is missing, inactive, or caller is not a
  participant.

Signed photo URLs do not expire in v1.1; a previously issued URL can continue
working after unmatch while its Cloudinary asset exists.
