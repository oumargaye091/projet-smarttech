# Incident 2 : ports mal saisis dans le pare-feu
- Symptome : la regle contenait 2289, sans 3389 ni 5902.
- Verification : nft list ruleset.
- Cause : faute de saisie, acceptee par le controle de syntaxe.
- Correction : remplacement de 2289 par 3389, 5902.
- Validation : nft list ruleset et Test-NetConnection.
