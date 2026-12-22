# Permanent Android signing lineage from 0.3.4-alpha

Owner approved a fresh signature after the original key could not be located.
Package ID remains `org.drnas.freecad.integrated`; versionCode 7.
New public certificate SHA-256: `96a794688fcb0d5ad48118ac75485a7b4654dde980e69bdb310a00d01a8a9f14`.
Old 0.3.3 certificate SHA-256: `5a0a1097132a74c2d93ab63dc2d5eeb6904ecd274f6f2d974da263a7526c0daf`.
Android will reject in-place installation over 0.3.3. Export/verify FCStd documents and user settings before any migration; never uninstall automatically. Same new signer is mandatory for subsequent updates.

Private key is PKCS12, RSA 3072. The owner must securely retain a copy and the password. Set repository Actions secrets `FREECAD_RELEASE_KEYSTORE_B64` (base64 PKCS12) and `FREECAD_RELEASE_STORE_PASS` (password); default alias `drnasfreecad`. Never commit or publish key material. The signer rejects incomplete or mismatched configuration; absent secrets permit diagnostic artifacts only. `NEW_RELEASE_CERTIFICATE_MATCH` indicates a verified new lineage, not compatibility with 0.3.3.

Native compile and existing cache are unaffected. Phone runtime validation is still required.
