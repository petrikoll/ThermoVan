# THERMOVAN lokální editor obsahu

Editor slouží pro úpravu textů webu a správu referencí bez online CMS.

## Spuštění

1. Dvojklik na `spustit-editor.bat`.
2. Otevře se editor: `http://127.0.0.1:8090/admin/`.
3. Náhled webu je na: `http://127.0.0.1:8090/`.

## Co editor mění

- `content.json` - texty webu, služby, reference, kontakty.
- `assets/references/` - nahrané fotografie referencí.

## Práce s referencemi

1. V editoru otevřete sekci `Reference`.
2. Přidejte nebo upravte položku.
3. Nahrajte fotografii.
4. Klikněte na `Uložit změny`.

Po uložení se web při dalším načtení aktualizuje podle `content.json`.

## Poznámka

Editor je určený pro lokální použití na počítači. Není potřeba databáze, WordPress ani placené CMS.

## E-mailové poptávky

Formulář na webu posílá poptávky na lokální server.

Bez SMTP nastavení:
- poptávka se uloží do `inquiries.json`
- e-mail se neodešle

Pro zapnutí e-mailu:
1. Zkopírujte `smtp_config.example.json` jako `smtp_config.json`.
2. Doplňte SMTP údaje e-mailové schránky.
3. Restartujte editor/server přes `spustit-editor.bat`.

Příklad:

```json
{
  "host": "smtp.vasedomena.cz",
  "port": 587,
  "starttls": true,
  "username": "info@thermovan.cz",
  "password": "heslo-nebo-app-password",
  "from_email": "info@thermovan.cz",
  "to_email": "info@thermovan.cz"
}
```

Na ostrém webu `thermovan.cz` bude potřeba hosting, který umí spustit tento backend, nebo se formulář napojí na SMTP/PHP řešení hostingu.
