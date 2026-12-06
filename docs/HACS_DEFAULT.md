# Car Costs in the official HACS list

Checklist and text for the pull request that adds `EdisonACDC/car-costs` to
[hacs/default](https://github.com/hacs/default), prepared on 2026-12-03 for release 0.4.0 and updated on 2026-12-06 for release 0.5.0.
**Nothing has been sent**: the pull request is opened by hand, after checking.

## Before opening it

- [x] Public repository, with description, topics and issues enabled.
- [x] `hacs.json` (name, minimum Home Assistant, `zip_release` + `filename`).
- [x] `manifest.json` with `documentation`, `issue_tracker`, `codeowners`, `version`.
- [x] Icons and logos in `custom_components/car_costs/brand/`.
- [x] README with installation and configuration; MIT licence.
- [x] HACS action (category `integration`, no `ignore`) and hassfest pass on `main`.
- [x] Full release (not a pre-release) made after those checks: v0.5.0, with `car_costs.zip` (version 0.5.0 inside).
- [x] 0.5.0rc9 checked on the real Home Assistant (2026.12.0) before the release.
- [ ] 0.5.0 installed from HACS on the real Home Assistant and working (offered to the 0.4.0 and the rc installations).
- [ ] Brand icon visible in Home Assistant (Settings → Devices & services).
- [ ] Not already listed or waiting: search `car-costs` in the list and in the open pull requests.
- [ ] If a newer stable release exists, use its links below and check its Actions run is green.
- [x] Betas from now on: b1…b9, then rc1…rc9, never b10/rc10 (the order of the versions).

The HACS action leaves one warning (not an error): the manifest has no `categories`.

## The change

1. Fork [hacs/default](https://github.com/hacs/default) with your **personal** account (not an organisation).
2. Create a **new branch** from the up-to-date `master`, for example `add-car-costs`.
3. In the file `integration` add this line in alphabetical order, between
   `"ediplomat/Home-Assistant-Frame-Energy-Art",` and `"EdisonACDC/rfid-access-control",`
   (check the neighbours again: the list changes):

   ```json
     "EdisonACDC/car-costs",
   ```

4. Change nothing else; one repository per pull request.
5. Open the pull request against `hacs:master`, leave *Allow edits by maintainers* on.

## Title

```text
Adds new integration [EdisonACDC/car-costs]
```

## Text

Use the template GitHub proposes; if it differs from this one, follow GitHub's.

```markdown
## Checklist

- [x] I've read the [publishing documentation](https://hacs.xyz/docs/publish/start).
- [x] I've added the [HACS action](https://hacs.xyz/docs/publish/action) to my repository.
- [x] (For integrations only) I've added the [hassfest action](https://developers.home-assistant.io/blog/2020/04/16/hassfest/) to my repository.
- [x] The actions are passing without any disabled checks in my repository.
- [x] I've added a link to the action run on my repository below in the links section.
- [x] I've created a new release of the repository after the validation actions were run successfully.

## Links

Link to current release: <https://github.com/EdisonACDC/car-costs/releases/tag/v0.5.0>
Link to successful HACS action (without the `ignore` key): <https://github.com/EdisonACDC/car-costs/actions/runs/47657453605>
Link to successful hassfest action (if integration): <https://github.com/EdisonACDC/car-costs/actions/runs/47657453605>

<!-- tid:73253df5-5376-4e68-8c16-b234da6a2de3 -->
```

## After opening it

- Do not ask for reviews and do not ping anyone: the template says the pull request would be closed.
- The queue takes weeks or months. If the bot reports a problem, fix it in this repository, publish a new
  release and answer in the pull request.
- Once merged: in the READMEs replace the custom-repository step with a plain search in HACS and change the
  `HACS-Custom` badge to `HACS-Default`.
