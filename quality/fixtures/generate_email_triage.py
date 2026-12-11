"""Generate multilingual fictional email-triage examples in RFC 5322 format."""

from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from email.policy import SMTP
from email.utils import format_datetime
from pathlib import Path

EMAILS = {
    "de": [
        ("Frage zum Stand meiner Anmeldung", "Guten Tag, ich habe mich letzte Woche beim RAV angemeldet. Können Sie mir sagen, ob mein Dossier vollständig ist?"),
        ("Arbeitgeberbescheinigung fehlt noch", "Mein früherer Arbeitgeber hat die Bescheinigung noch nicht geschickt. Reicht eine Kopie meiner letzten Lohnabrechnung vorläufig aus?"),
        ("Taggeld für Februar nicht eingetroffen", "Die Zahlung für Februar ist noch nicht auf meinem Konto angekommen. Können Sie bitte prüfen, ob die Auszahlung bereits veranlasst wurde?"),
        ("Rückfrage zur Berechnung des Taggelds", "In der Abrechnung wurde ein tieferer versicherter Verdienst berücksichtigt als erwartet. Bitte erklären Sie mir, welche Lohnmonate Sie verwendet haben."),
        ("Nachweis meiner Arbeitsbemühungen", "Anbei sende ich meine Bewerbungsübersicht für den Monat März. Bitte bestätigen Sie kurz den Eingang der Unterlagen."),
        ("Beratungstermin verschieben", "Wegen eines Vorstellungsgesprächs kann ich den Termin am Donnerstag nicht wahrnehmen. Wäre am Freitagvormittag ein Ersatztermin möglich?"),
        ("Einsprache gegen die Einstellung", "Ich möchte gegen die Verfügung vom 12. März Einsprache erheben. Bitte teilen Sie mir mit, welche Belege ich zusätzlich einreichen soll."),
        ("Arztzeugnis für diese Woche", "Wegen Krankheit bin ich bis einschliesslich Freitag arbeitsunfähig. Das Arztzeugnis habe ich dieser Nachricht beigefügt."),
        ("Neue Wohnadresse ab April", "Ab dem 1. April wohne ich an der Seestrasse 18 in Biel. Bitte aktualisieren Sie meine Adresse und bestätigen Sie die Änderung."),
        ("Änderung meiner Bankverbindung", "Meine bisherige Kontoverbindung wird geschlossen. Welche Unterlagen benötigen Sie, damit künftige Zahlungen auf mein neues Konto gehen?"),
        ("Zwischenverdienst im März melden", "Ich habe im März an sechs Tagen temporär gearbeitet und CHF 840 verdient. Das ausgefüllte Formular sende ich im Anhang."),
        ("Kurzarbeit für unseren Betrieb", "Unsere Auftragslage ist stark zurückgegangen. Bitte senden Sie uns die aktuellen Unterlagen für einen Antrag auf Kurzarbeitsentschädigung."),
        ("Welche Unterlagen fehlen meinem Antrag?", "Im Onlineportal steht, dass mein Antrag pendent ist. Können Sie mir die noch fehlenden Dokumente und die Einreichungsfrist nennen?"),
        ("Zugang zum Onlineportal funktioniert nicht", "Seit heute erhalte ich beim Anmelden eine Fehlermeldung. Ich muss diese Woche noch meine Arbeitsbemühungen erfassen; können Sie helfen?"),
        ("Geplante Auslandabwesenheit im Mai", "Ich möchte vom 10. bis 14. Mai verreisen. Muss ich die Abwesenheit vorgängig melden oder bewilligen lassen?"),
        ("Kursbesuch während der Stellensuche", "Ein Weiterbildungskurs beginnt nächsten Monat und dauert zwei Wochen. Kann ich teilnehmen, ohne meinen Anspruch auf Taggeld zu gefährden?"),
        ("Vorstellungsgespräch während der Arbeitszeit", "Ein Arbeitgeber hat mich für Mittwoch um 10 Uhr eingeladen. Muss ich den Termin meinem RAV-Berater melden oder belegen?"),
        ("Antrag auf Insolvenzentschädigung", "Mein Arbeitgeber hat Konkurs angemeldet und zwei Monatslöhne nicht bezahlt. Welche Formulare muss ich für die Insolvenzentschädigung einreichen?"),
        ("Steuerbescheinigung für letztes Jahr", "Für meine Steuererklärung brauche ich eine Bescheinigung über die im vergangenen Jahr ausbezahlten Leistungen. Können Sie sie mir zustellen?"),
        ("Rückzahlung einer doppelten Zahlung", "Ich glaube, im letzten Monat wurde derselbe Betrag zweimal überwiesen. Bitte prüfen Sie das und teilen Sie mir mit, wie ich eine Überzahlung zurückerstatten soll."),
        ("Neue Stelle ab 1. Juni", "Ich habe eine Stelle gefunden und beginne am 1. Juni. Welche Angaben benötigen Sie noch, und bis wann muss ich die Arbeitsaufnahme melden?"),
        ("Betreuungspflicht und Beratungstermin", "Die Betreuung meines Kindes fällt am Montag kurzfristig aus. Kann ich den Beratungstermin telefonisch wahrnehmen oder einen neuen Termin vereinbaren?"),
        ("Fristverlängerung für fehlende Belege", "Die angeforderten Unterlagen erhalte ich erst nächste Woche von meinem ehemaligen Arbeitgeber. Ich bitte deshalb um eine kurze Verlängerung der Einreichungsfrist."),
        ("Absage nach einem Bewerbungsgespräch", "Nach dem Gespräch vom Dienstag habe ich heute eine Absage erhalten. Soll ich diese für meinen Nachweis der Arbeitsbemühungen weiterleiten?"),
        ("Frage zur selbstständigen Nebentätigkeit", "Ich möchte gelegentlich kleine Reparaturaufträge annehmen. Muss ich diese Tätigkeit vor Beginn anmelden, auch wenn der Verdienst unregelmässig ist?"),
        ("Eingangsbestätigung für die Anhänge", "Ich habe Ihnen heute das ausgefüllte Formular und die verlangten Belege geschickt. Bitte bestätigen Sie, dass alle drei Anhänge lesbar angekommen sind."),
    ],
    "fr": [
        ("Suivi de mon inscription", "Bonjour, je me suis inscrit au chômage la semaine dernière. Pourriez-vous me dire si mon dossier est complet ?"),
        ("Attestation de l'employeur toujours manquante", "Mon ancien employeur ne m'a pas encore envoyé l'attestation. Une copie de ma dernière fiche de salaire peut-elle suffire provisoirement ?"),
        ("Indemnité de février non reçue", "Le versement de février n'est toujours pas arrivé sur mon compte. Pourriez-vous vérifier si le paiement a été effectué ?"),
        ("Question sur le calcul de l'indemnité", "Le gain assuré indiqué dans le décompte est inférieur à celui que j'attendais. Pourriez-vous m'expliquer quels mois de salaire ont été pris en compte ?"),
        ("Preuve de mes recherches d'emploi", "Vous trouverez en pièce jointe le récapitulatif de mes candidatures pour le mois de mars. Merci de confirmer la réception du document."),
        ("Déplacer mon rendez-vous de conseil", "Je ne peux pas assister au rendez-vous de jeudi en raison d'un entretien d'embauche. Serait-il possible de fixer un autre rendez-vous vendredi matin ?"),
        ("Opposition à la décision de suspension", "Je souhaite faire opposition à la décision du 12 mars. Pourriez-vous m'indiquer quelles pièces justificatives supplémentaires je dois fournir ?"),
        ("Certificat médical pour cette semaine", "Je suis en incapacité de travail jusqu'à vendredi inclus. Vous trouverez mon certificat médical en pièce jointe."),
        ("Nouvelle adresse dès avril", "J'habiterai au 18, rue du Lac à Bienne dès le 1er avril. Merci de mettre mon adresse à jour et de me confirmer la modification."),
        ("Modification de mes coordonnées bancaires", "Mon compte actuel va être clôturé. Quels documents vous faut-il pour verser les prochaines indemnités sur mon nouveau compte ?"),
        ("Déclarer un gain intermédiaire en mars", "J'ai travaillé six jours en temporaire en mars et gagné 840 francs. Je vous envoie le formulaire rempli en pièce jointe."),
        ("Demande de réduction de l'horaire de travail", "Nos commandes ont fortement diminué. Pourriez-vous nous transmettre les documents à jour pour déposer une demande de RHT ?"),
        ("Documents manquants dans mon dossier", "Le portail indique que ma demande est en attente. Pourriez-vous préciser les pièces manquantes et le délai pour les transmettre ?"),
        ("Impossible d'accéder au portail en ligne", "Depuis ce matin, un message d'erreur apparaît lorsque je me connecte. Je dois saisir mes recherches d'emploi cette semaine ; pouvez-vous m'aider ?"),
        ("Absence à l'étranger prévue en mai", "Je souhaiterais voyager du 10 au 14 mai. Dois-je annoncer cette absence à l'avance ou obtenir une autorisation ?"),
        ("Suivre une formation pendant ma recherche", "Une formation continue de deux semaines commence le mois prochain. Puis-je y participer sans compromettre mon droit aux indemnités ?"),
        ("Entretien d'embauche pendant un rendez-vous", "Un employeur m'a convoqué mercredi à 10 heures. Dois-je annoncer ou justifier cet entretien auprès de mon conseiller ORP ?"),
        ("Demande d'indemnité en cas d'insolvabilité", "Mon employeur a fait faillite et n'a pas versé deux salaires mensuels. Quels formulaires dois-je fournir pour demander l'indemnité ?"),
        ("Attestation fiscale pour l'année passée", "J'ai besoin d'une attestation des prestations versées l'année dernière pour ma déclaration d'impôts. Pourriez-vous me l'envoyer ?"),
        ("Remboursement d'un versement en double", "Je crois que le même montant a été versé deux fois le mois dernier. Merci de vérifier et de m'indiquer comment rembourser le trop-perçu."),
        ("Nouvel emploi dès le 1er juin", "J'ai trouvé un emploi et commencerai le 1er juin. Quelles informations vous faut-il et quand dois-je annoncer ma prise de poste ?"),
        ("Obligation de garde et rendez-vous ORP", "La personne qui garde mon enfant n'est pas disponible lundi. Puis-je faire l'entretien par téléphone ou fixer une autre date ?"),
        ("Demande de prolongation du délai", "Mon ancien employeur ne pourra m'envoyer les justificatifs demandés que la semaine prochaine. Je sollicite un bref délai supplémentaire."),
        ("Refus après un entretien d'embauche", "J'ai reçu aujourd'hui un refus après l'entretien de mardi. Dois-je vous le transmettre comme preuve de mes recherches d'emploi ?"),
        ("Question sur une activité indépendante accessoire", "Je souhaite accepter occasionnellement de petits travaux de réparation. Dois-je annoncer cette activité avant de commencer, même si le revenu varie ?"),
        ("Confirmation de réception des pièces jointes", "Je viens de vous envoyer le formulaire rempli et les justificatifs demandés. Merci de confirmer que les trois pièces jointes sont lisibles."),
    ],
    "it": [
        ("Stato della mia iscrizione", "Buongiorno, mi sono iscritto alla disoccupazione la settimana scorsa. Potete dirmi se la mia pratica è completa?"),
        ("Attestato del datore di lavoro mancante", "Il mio ex datore di lavoro non mi ha ancora inviato l'attestato. Per il momento può bastare una copia dell'ultima busta paga?"),
        ("Indennità di febbraio non ricevuta", "L'accredito di febbraio non è ancora arrivato sul mio conto. Potete verificare se il pagamento è stato disposto?"),
        ("Domanda sul calcolo dell'indennità", "Il guadagno assicurato indicato nel conteggio è inferiore a quello previsto. Potete spiegarmi quali mesi di salario sono stati considerati?"),
        ("Prova delle ricerche di lavoro", "In allegato invio il riepilogo delle candidature per il mese di marzo. Vi chiedo di confermare la ricezione del documento."),
        ("Spostamento dell'appuntamento di consulenza", "Giovedì non posso partecipare all'appuntamento a causa di un colloquio di lavoro. Sarebbe possibile fissarne uno venerdì mattina?"),
        ("Opposizione alla decisione di sospensione", "Desidero fare opposizione alla decisione del 12 marzo. Potete indicarmi quali documenti giustificativi devo ancora presentare?"),
        ("Certificato medico per questa settimana", "Sono inabile al lavoro fino a venerdì compreso. Ho allegato il certificato medico a questo messaggio."),
        ("Nuovo indirizzo da aprile", "Dal 1° aprile abiterò in Via del Lago 18 a Bienne. Vi chiedo di aggiornare il mio indirizzo e confermare la modifica."),
        ("Modifica delle coordinate bancarie", "Il mio conto attuale verrà chiuso. Quali documenti vi servono per versare le prossime indennità sul nuovo conto?"),
        ("Dichiarazione del guadagno intermedio di marzo", "A marzo ho lavorato sei giorni come interinale e guadagnato 840 franchi. Invio il modulo compilato in allegato."),
        ("Domanda di indennità per lavoro ridotto", "Gli ordini della nostra azienda sono diminuiti notevolmente. Potete inviarci la documentazione aggiornata per presentare una domanda di lavoro ridotto?"),
        ("Documenti mancanti nella mia pratica", "Il portale indica che la mia domanda è in sospeso. Potete specificare quali documenti mancano e il termine per inviarli?"),
        ("Problema di accesso al portale online", "Da stamattina compare un messaggio di errore quando provo ad accedere. Questa settimana devo registrare le ricerche di lavoro; potete aiutarmi?"),
        ("Assenza all'estero prevista a maggio", "Vorrei partire dal 10 al 14 maggio. Devo comunicare in anticipo questa assenza o chiedere un'autorizzazione?"),
        ("Corso di formazione durante la ricerca di lavoro", "Il mese prossimo inizia un corso di perfezionamento di due settimane. Posso frequentarlo senza compromettere il diritto alle indennità?"),
        ("Colloquio di lavoro durante un appuntamento", "Un datore di lavoro mi ha convocato mercoledì alle 10. Devo annunciare o giustificare il colloquio al mio consulente URC?"),
        ("Domanda di indennità per insolvenza", "Il mio datore di lavoro è fallito e non ha pagato due mensilità. Quali moduli devo presentare per chiedere l'indennità per insolvenza?"),
        ("Attestato fiscale per l'anno scorso", "Per la dichiarazione fiscale mi serve un attestato delle prestazioni ricevute l'anno scorso. Potete inviarmelo?"),
        ("Restituzione di un pagamento doppio", "Credo che il mese scorso sia stato versato due volte lo stesso importo. Vi chiedo di verificare e indicarmi come restituire l'eccedenza."),
        ("Nuovo impiego dal 1° giugno", "Ho trovato un lavoro e inizierò il 1° giugno. Quali informazioni vi servono e quando devo comunicare l'inizio dell'attività?"),
        ("Obbligo di custodia e appuntamento URC", "Lunedì la persona che si occupa di mio figlio non è disponibile. Posso fare il colloquio per telefono o fissare un'altra data?"),
        ("Richiesta di proroga del termine", "Il mio ex datore di lavoro potrà inviarmi i documenti richiesti solo la prossima settimana. Chiedo una breve proroga del termine."),
        ("Rifiuto dopo un colloquio di lavoro", "Oggi ho ricevuto un rifiuto dopo il colloquio di martedì. Devo inoltrarlo come prova delle mie ricerche di lavoro?"),
        ("Domanda su un'attività indipendente accessoria", "Vorrei accettare occasionalmente piccoli lavori di riparazione. Devo annunciare l'attività prima di iniziare anche se il guadagno è irregolare?"),
        ("Conferma di ricezione degli allegati", "Vi ho appena inviato il modulo compilato e i documenti richiesti. Potete confermare che tutti e tre gli allegati sono leggibili?"),
    ],
    "en": [
        ("Status of my registration", "Hello, I registered with the employment office last week. Could you tell me whether my file is complete?"),
        ("Employer certificate still missing", "My former employer has not sent the certificate yet. Would a copy of my last payslip be sufficient for now?"),
        ("February benefit payment not received", "The February payment has not reached my account. Could you check whether the transfer has been issued?"),
        ("Question about my benefit calculation", "The insured earnings shown on my statement are lower than I expected. Please explain which salary months were used."),
        ("Proof of my job-search activities", "Attached is my application log for March. Please confirm that you have received the document."),
        ("Reschedule my counselling appointment", "I cannot attend Thursday's appointment because of a job interview. Could we arrange another time on Friday morning?"),
        ("Appeal against the suspension decision", "I would like to appeal the decision dated 12 March. Please tell me which additional supporting documents I should submit."),
        ("Medical certificate for this week", "I am unable to work through Friday. My medical certificate is attached to this message."),
        ("New home address from April", "I will move to 18 Seestrasse, Biel, on 1 April. Please update my address and confirm the change."),
        ("Change to my bank details", "My current account is being closed. What documents do you need to send future benefit payments to my new account?"),
        ("Reporting interim earnings for March", "I worked six temporary shifts in March and earned CHF 840. The completed form is attached."),
        ("Short-time work compensation request", "Our company has experienced a significant drop in orders. Please send us the current documents to apply for short-time work compensation."),
        ("Which documents are missing from my file?", "The online portal says my application is pending. Could you list the missing documents and the deadline for sending them?"),
        ("Cannot access the online portal", "I have received an error message every time I sign in today. I need to record my job-search activities this week; can you help?"),
        ("Planned trip abroad in May", "I would like to travel from 10 to 14 May. Do I need to report this absence in advance or request approval?"),
        ("Training course during my job search", "A two-week training course starts next month. Can I attend without affecting my eligibility for benefits?"),
        ("Job interview during a counselling appointment", "An employer has invited me to an interview at 10 a.m. on Wednesday. Do I need to report or document it to my adviser?"),
        ("Insolvency compensation application", "My employer has gone bankrupt and has not paid two months of wages. Which forms should I submit to claim insolvency compensation?"),
        ("Tax certificate for last year", "I need a statement of the benefits paid last year for my tax return. Could you send me the certificate?"),
        ("Repayment of a duplicate payment", "I think the same amount was transferred twice last month. Please check and let me know how to repay the overpayment."),
        ("Starting a new job on 1 June", "I have found a job and will start on 1 June. What information do you need, and when should I report my start date?"),
        ("Care responsibilities and my appointment", "My childcare arrangement has fallen through for Monday. Can I have the counselling meeting by phone or reschedule it?"),
        ("Request to extend the document deadline", "My former employer can only send the requested documents next week. I would therefore like a short extension to the submission deadline."),
        ("Rejected after a job interview", "I received a rejection today after Tuesday's interview. Should I forward it as evidence of my job-search activity?"),
        ("Question about occasional self-employment", "I would like to take occasional small repair jobs. Do I need to report this before starting, even if the income is irregular?"),
        ("Please confirm receipt of my attachments", "I have just sent the completed form and requested evidence. Please confirm that all three attachments arrived and are readable."),
    ],
}

SENDER_NAMES = {
    "de": "Beispielperson",
    "fr": "Personne exemple",
    "it": "Persona esempio",
    "en": "Example person",
}


def generate_emails(output_dir: Path) -> int:
    """Write one RFC 5322 .eml file per example and return the file count."""
    generated = 0
    base_date = datetime(2025, 1, 1, 9, 0, tzinfo=timezone.utc)
    for language, messages in EMAILS.items():
        language_dir = output_dir / language
        language_dir.mkdir(parents=True, exist_ok=True)
        for index, (subject, body) in enumerate(messages, start=1):
            message = EmailMessage(policy=SMTP.clone(linesep="\n"))
            message["From"] = (
                f'{SENDER_NAMES[language]} {index:02d} '
                f"<person{index:02d}@{language}.example>"
            )
            message["To"] = f"triage@{language}.example"
            message["Date"] = format_datetime(base_date + timedelta(days=index))
            message["Message-ID"] = f"<{language}-triage-{index:03d}@fixtures.example>"
            message["Subject"] = subject
            message.set_content(body)
            output_path = language_dir / f"email_{index:03d}.eml"
            output_path.write_bytes(message.as_bytes())
            generated += 1
    return generated


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).parent / "email_triage",
        help="Directory for generated language folders and .eml files",
    )
    args = parser.parse_args()
    count = generate_emails(args.output_dir)
    print(f"Generated {count} email fixtures in {args.output_dir}")


if __name__ == "__main__":
    main()
