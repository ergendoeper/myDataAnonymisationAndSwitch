"""Generate coded email-triage examples in 35 additional languages."""

from __future__ import annotations

import argparse
import csv
import hashlib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from email.policy import SMTP
from email.utils import format_datetime
from pathlib import Path

TOPICS = (
    "Registration status",
    "Employer certificate",
    "Benefit payment",
    "Benefit calculation",
    "Job-search activities",
    "Counselling appointment",
    "Appeal against suspension",
    "Medical certificate",
    "Change of address",
    "Bank details",
    "Interim earnings",
    "Short-time work",
    "Missing documents",
    "Portal access",
    "Absence abroad",
    "Training course",
    "Job interview",
    "Insolvency compensation",
    "Tax certificate",
    "Duplicate payment",
    "New employment",
    "Childcare arrangements",
    "Deadline extension",
    "Job application rejection",
    "Self-employment",
    "Attachment receipt",
)

# C0-C3 map to the repository's existing PUBLIC-to-SECRET classification order.
TOPIC_CLASSES = (
    "C0", "C2", "C2", "C2", "C2", "C2", "C2", "C3", "C2", "C3",
    "C2", "C1", "C2", "C1", "C2", "C0", "C2", "C2", "C2", "C2",
    "C2", "C2", "C2", "C2", "C2", "C1",
)
CLASSIFICATIONS = {
    "C0": "PUBLIC",
    "C1": "INTERNAL",
    "C2": "CONFIDENTIAL",
    "C3": "SECRET",
}

# Each entry contains the localized topic labels and four body templates ordered
# by classification code. Quoting the topic keeps the templates grammatical in
# languages where noun inflection depends on context.
LANGUAGES = {
    "es": {
        "name": "Español",
        "titles": "Estado de inscripción|Certificado del empleador|Pago de prestaciones|Cálculo de prestaciones|Búsqueda de empleo|Cita de asesoramiento|Recurso contra la suspensión|Certificado médico|Cambio de domicilio|Datos bancarios|Ingresos intermedios|Trabajo a tiempo reducido|Documentos pendientes|Acceso al portal|Ausencia en el extranjero|Curso de formación|Entrevista de trabajo|Indemnización por insolvencia|Certificado fiscal|Pago duplicado|Nuevo empleo|Cuidado infantil|Prórroga del plazo|Rechazo de candidatura|Actividad independiente|Confirmación de archivos adjuntos",
        "bodies": (
            "Hola, quisiera información general sobre «{topic}». ¿Podrían indicarme dónde consultar la información pública?",
            "Hola, tengo una consulta operativa sobre «{topic}». Por favor, deriven este mensaje al equipo adecuado; no incluye datos de ningún expediente personal.",
            "Hola, mi consulta se refiere a mi expediente personal y a «{topic}». Les agradecería que la trataran de forma confidencial y me indicaran qué documentos necesito.",
            "Hola, este mensaje sobre «{topic}» contiene información muy sensible. Limiten el acceso al equipo autorizado para el expediente.",
        ),
    },
    "pt": {
        "name": "Português",
        "titles": "Estado da inscrição|Certificado do empregador|Pagamento de prestações|Cálculo das prestações|Procura de emprego|Marcação de aconselhamento|Recurso contra suspensão|Certificado médico|Alteração de morada|Dados bancários|Rendimentos intercalares|Trabalho a tempo reduzido|Documentos em falta|Acesso ao portal|Ausência no estrangeiro|Curso de formação|Entrevista de emprego|Indemnização por insolvência|Certificado fiscal|Pagamento duplicado|Novo emprego|Cuidados infantis|Prorrogação do prazo|Rejeição de candidatura|Atividade independente|Confirmação dos anexos",
        "bodies": (
            "Olá, gostaria de obter informações gerais sobre «{topic}». Pode indicar-me onde consultar as orientações públicas?",
            "Olá, tenho uma questão operacional sobre «{topic}». Encaminhe esta mensagem para a equipa adequada; não contém dados de um processo pessoal.",
            "Olá, a minha questão diz respeito ao meu processo pessoal e a «{topic}». Tratem-na, por favor, de forma confidencial e indiquem-me os documentos necessários.",
            "Olá, esta mensagem sobre «{topic}» contém informações muito sensíveis. Restrinjam o acesso à equipa autorizada do processo.",
        ),
    },
    "nl": {
        "name": "Nederlands",
        "titles": "Status van inschrijving|Werkgeversverklaring|Uitbetaling van uitkering|Berekening van uitkering|Sollicitatieactiviteiten|Adviesafspraak|Bezwaar tegen schorsing|Medische verklaring|Adreswijziging|Bankgegevens|Tusseninkomsten|Tijdelijke werktijdverkorting|Ontbrekende documenten|Toegang tot portaal|Afwezigheid in het buitenland|Opleidingscursus|Sollicitatiegesprek|Insolventievergoeding|Belastingverklaring|Dubbele betaling|Nieuwe baan|Kinderopvang|Verlenging van termijn|Afwijzing van sollicitatie|Zelfstandige activiteit|Bevestiging van bijlagen",
        "bodies": (
            "Hallo, ik wil graag algemene informatie over «{topic}». Kunt u mij verwijzen naar de openbare informatie hierover?",
            "Hallo, ik heb een operationele vraag over «{topic}». Wilt u dit bericht naar het juiste team doorsturen? Het bevat geen persoonsgegevens uit een dossier.",
            "Hallo, mijn vraag gaat over mijn persoonlijke dossier en «{topic}». Behandel dit alstublieft vertrouwelijk en laat weten welke documenten nodig zijn.",
            "Hallo, dit bericht over «{topic}» bevat zeer gevoelige informatie. Beperk de toegang tot het bevoegde dossierteam.",
        ),
    },
    "sv": {
        "name": "Svenska",
        "titles": "Status för registrering|Arbetsgivarintyg|Utbetalning av ersättning|Beräkning av ersättning|Arbetssökandeaktiviteter|Rådgivningsmöte|Överklagande av avstängning|Läkarintyg|Adressändring|Bankuppgifter|Mellaninkomster|Korttidsarbete|Saknade dokument|Portalåtkomst|Frånvaro utomlands|Utbildningskurs|Anställningsintervju|Insolvensersättning|Skatteintyg|Dubbel utbetalning|Nytt arbete|Barnomsorg|Förlängd tidsfrist|Avslag på jobbansökan|Egen verksamhet|Bekräftelse på bilagor",
        "bodies": (
            "Hej, jag önskar allmän information om «{topic}». Kan ni hänvisa mig till den offentliga vägledningen?",
            "Hej, jag har en administrativ fråga om «{topic}». Vänligen skicka meddelandet till rätt team; det innehåller inga personuppgifter från ett ärende.",
            "Hej, min fråga gäller mitt personliga ärende och «{topic}». Behandla den konfidentiellt och meddela vilka handlingar som behövs.",
            "Hej, det här meddelandet om «{topic}» innehåller mycket känslig information. Begränsa åtkomsten till behöriga handläggare.",
        ),
    },
    "no": {
        "name": "Norsk bokmål",
        "titles": "Status for registrering|Arbeidsgiverattest|Utbetaling av ytelse|Beregning av ytelse|Jobbsøkeraktiviteter|Veiledningsmøte|Klage på suspensjon|Legeerklæring|Adresseendring|Bankopplysninger|Mellominntekt|Korttidsarbeid|Manglende dokumenter|Tilgang til portal|Fravær i utlandet|Opplæringskurs|Jobbintervju|Insolvenskompensasjon|Skatteattest|Dobbeltutbetaling|Ny jobb|Barnepass|Forlengelse av frist|Avslag på jobbsøknad|Selvstendig virksomhet|Bekreftelse på vedlegg",
        "bodies": (
            "Hei, jeg ønsker generell informasjon om «{topic}». Kan dere vise meg hvor jeg finner offentlig veiledning?",
            "Hei, jeg har et administrativt spørsmål om «{topic}». Videresend gjerne meldingen til riktig team; den inneholder ingen personopplysninger fra en sak.",
            "Hei, spørsmålet gjelder min personlige sak og «{topic}». Behandle det konfidensielt, og gi beskjed om hvilke dokumenter som trengs.",
            "Hei, denne meldingen om «{topic}» inneholder svært sensitive opplysninger. Begrens tilgangen til autoriserte saksbehandlere.",
        ),
    },
    "da": {
        "name": "Dansk",
        "titles": "Status for tilmelding|Arbejdsgivererklæring|Udbetaling af ydelse|Beregning af ydelse|Jobsøgningsaktiviteter|Vejledningsmøde|Klage over suspension|Lægeerklæring|Adresseændring|Bankoplysninger|Mellemindtægt|Arbejdsfordeling|Manglende dokumenter|Adgang til portal|Fravær i udlandet|Uddannelseskursus|Jobsamtale|Insolvensgodtgørelse|Skatteattest|Dobbeltbetaling|Nyt arbejde|Børnepasning|Fristforlængelse|Afslag på jobansøgning|Selvstændig aktivitet|Bekræftelse på vedhæftninger",
        "bodies": (
            "Hej, jeg vil gerne have generel information om «{topic}». Kan I henvise mig til den offentlige vejledning?",
            "Hej, jeg har et administrativt spørgsmål om «{topic}». Send venligst beskeden til det rette team; den indeholder ingen personoplysninger fra en sag.",
            "Hej, min henvendelse vedrører min personlige sag og «{topic}». Behandl den fortroligt, og oplys hvilke dokumenter der er nødvendige.",
            "Hej, denne besked om «{topic}» indeholder meget følsomme oplysninger. Begræns adgangen til autoriserede sagsbehandlere.",
        ),
    },
    "fi": {
        "name": "Suomi",
        "titles": "Rekisteröinnin tila|Työnantajan todistus|Etuuden maksu|Etuuden laskenta|Työnhaun toimet|Neuvonta-aika|Valitus keskeytyksestä|Lääkärintodistus|Osoitteenmuutos|Pankkitiedot|Väliaikaiset ansiot|Lyhennetty työaika|Puuttuvat asiakirjat|Portaalin käyttö|Poissaolo ulkomailla|Koulutuskurssi|Työhaastattelu|Maksukyvyttömyyskorvaus|Verotodistus|Kaksinkertainen maksu|Uusi työpaikka|Lastenhoitojärjestelyt|Määräajan pidennys|Työhakemuksen hylkäys|Itsenäinen ammatinharjoittaminen|Liitteiden vastaanottovahvistus",
        "bodies": (
            "Hei, pyydän yleistä tietoa aiheesta «{topic}». Voitteko ohjata minut julkiseen ohjeistukseen?",
            "Hei, minulla on hallinnollinen kysymys aiheesta «{topic}». Välittäkää viesti oikealle tiimille; se ei sisällä henkilötietoja asiakasasiasta.",
            "Hei, kysymykseni koskee henkilökohtaista asiaani ja aihetta «{topic}». Käsitelkää asia luottamuksellisesti ja kertokaa tarvittavat asiakirjat.",
            "Hei, tämä aihetta «{topic}» koskeva viesti sisältää erittäin arkaluonteisia tietoja. Rajatkaa käyttöoikeus valtuutetuille käsittelijöille.",
        ),
    },
    "pl": {
        "name": "Polski",
        "titles": "Status rejestracji|Zaświadczenie od pracodawcy|Wypłata świadczenia|Obliczenie świadczenia|Aktywność w poszukiwaniu pracy|Spotkanie doradcze|Odwołanie od zawieszenia|Zaświadczenie lekarskie|Zmiana adresu|Dane bankowe|Dochód pośredni|Praca w skróconym wymiarze|Brakujące dokumenty|Dostęp do portalu|Nieobecność za granicą|Kurs szkoleniowy|Rozmowa kwalifikacyjna|Odszkodowanie z tytułu niewypłacalności|Zaświadczenie podatkowe|Podwójna płatność|Nowe zatrudnienie|Opieka nad dzieckiem|Przedłużenie terminu|Odrzucenie podania o pracę|Działalność na własny rachunek|Potwierdzenie załączników",
        "bodies": (
            "Dzień dobry, proszę o ogólne informacje na temat „{topic}”. Czy mogą Państwo wskazać publiczne wytyczne?",
            "Dzień dobry, mam pytanie administracyjne dotyczące „{topic}”. Proszę przekazać tę wiadomość właściwemu zespołowi; nie zawiera danych osobowych z akt.",
            "Dzień dobry, moje pytanie dotyczy mojej indywidualnej sprawy i „{topic}”. Proszę potraktować je poufnie i wskazać wymagane dokumenty.",
            "Dzień dobry, ta wiadomość dotycząca „{topic}” zawiera bardzo wrażliwe informacje. Proszę ograniczyć dostęp do upoważnionych osób.",
        ),
    },
    "cs": {
        "name": "Čeština",
        "titles": "Stav registrace|Potvrzení od zaměstnavatele|Výplata dávky|Výpočet dávky|Aktivity při hledání práce|Konzultační schůzka|Odvolání proti pozastavení|Lékařské potvrzení|Změna adresy|Bankovní údaje|Mezivýdělek|Zkrácená pracovní doba|Chybějící dokumenty|Přístup k portálu|Nepřítomnost v zahraničí|Školení|Pracovní pohovor|Náhrada při platební neschopnosti|Daňové potvrzení|Dvojí platba|Nové zaměstnání|Péče o děti|Prodloužení lhůty|Odmítnutí žádosti o práci|Samostatná výdělečná činnost|Potvrzení příloh",
        "bodies": (
            "Dobrý den, žádám o obecné informace k tématu „{topic}“. Můžete mě odkázat na veřejné pokyny?",
            "Dobrý den, mám provozní dotaz k tématu „{topic}“. Předejte prosím zprávu příslušnému týmu; neobsahuje osobní údaje ze spisu.",
            "Dobrý den, můj dotaz se týká mého osobního spisu a tématu „{topic}“. Zacházejte s ním prosím důvěrně a sdělte mi požadované dokumenty.",
            "Dobrý den, tato zpráva k tématu „{topic}“ obsahuje velmi citlivé informace. Omezte přístup pouze na oprávněné pracovníky.",
        ),
    },
    "sk": {
        "name": "Slovenčina",
        "titles": "Stav registrácie|Potvrdenie od zamestnávateľa|Výplata dávky|Výpočet dávky|Aktivity pri hľadaní práce|Poradenské stretnutie|Odvolanie proti pozastaveniu|Lekárske potvrdenie|Zmena adresy|Bankové údaje|Medzizárobok|Skrátený pracovný čas|Chýbajúce dokumenty|Prístup k portálu|Neprítomnosť v zahraničí|Vzdelávací kurz|Pracovný pohovor|Náhrada pri platobnej neschopnosti|Daňové potvrdenie|Dvojitá platba|Nové zamestnanie|Starostlivosť o dieťa|Predĺženie lehoty|Odmietnutie žiadosti o prácu|Samostatná zárobková činnosť|Potvrdenie príloh",
        "bodies": (
            "Dobrý deň, prosím o všeobecné informácie k téme „{topic}“. Môžete ma nasmerovať na verejné pokyny?",
            "Dobrý deň, mám prevádzkovú otázku k téme „{topic}“. Postúpte správu príslušnému tímu; neobsahuje osobné údaje zo spisu.",
            "Dobrý deň, moja otázka sa týka môjho osobného spisu a témy „{topic}“. Zaobchádzajte s ňou dôverne a oznámte mi potrebné dokumenty.",
            "Dobrý deň, táto správa o téme „{topic}“ obsahuje veľmi citlivé informácie. Prístup obmedzte na oprávnených pracovníkov.",
        ),
    },
    "sl": {
        "name": "Slovenščina",
        "titles": "Stanje prijave|Potrdilo delodajalca|Izplačilo nadomestila|Izračun nadomestila|Aktivnosti iskanja zaposlitve|Svetovalni sestanek|Pritožba zoper začasno ustavitev|Zdravniško potrdilo|Sprememba naslova|Bančni podatki|Vmesni zaslužek|Delo s skrajšanim časom|Manjkajoči dokumenti|Dostop do portala|Odsotnost v tujini|Tečaj usposabljanja|Razgovor za zaposlitev|Nadomestilo ob insolventnosti|Davčno potrdilo|Dvojno plačilo|Nova zaposlitev|Varstvo otrok|Podaljšanje roka|Zavrnitev prijave na delovno mesto|Samostojna dejavnost|Potrdilo o prilogah",
        "bodies": (
            "Pozdravljeni, prosim za splošne informacije o temi »{topic}«. Mi lahko posredujete javna navodila?",
            "Pozdravljeni, imam operativno vprašanje o temi »{topic}«. Sporočilo posredujte ustrezni ekipi; ne vsebuje osebnih podatkov iz spisa.",
            "Pozdravljeni, moje vprašanje se nanaša na moj osebni primer in temo »{topic}«. Obravnavajte ga zaupno in sporočite, katere dokumente potrebujete.",
            "Pozdravljeni, to sporočilo o temi »{topic}« vsebuje zelo občutljive podatke. Dostop omejite na pooblaščene osebe.",
        ),
    },
    "hr": {
        "name": "Hrvatski",
        "titles": "Status prijave|Potvrda poslodavca|Isplata naknade|Obračun naknade|Aktivnosti traženja posla|Savjetodavni sastanak|Žalba na obustavu|Liječnička potvrda|Promjena adrese|Bankovni podaci|Privremena zarada|Skraćeno radno vrijeme|Dokumenti koji nedostaju|Pristup portalu|Odsutnost u inozemstvu|Tečaj osposobljavanja|Razgovor za posao|Naknada zbog nesolventnosti|Porezna potvrda|Dvostruka uplata|Novo zaposlenje|Briga o djeci|Produljenje roka|Odbijena prijava za posao|Samostalna djelatnost|Potvrda o privicima",
        "bodies": (
            "Poštovani, molim opće informacije o temi „{topic}”. Možete li me uputiti na javne smjernice?",
            "Poštovani, imam operativno pitanje o temi „{topic}”. Proslijedite poruku nadležnom timu; ne sadrži osobne podatke iz predmeta.",
            "Poštovani, moje pitanje odnosi se na moj osobni predmet i temu „{topic}”. Molim povjerljivo postupanje i popis potrebnih dokumenata.",
            "Poštovani, ova poruka o temi „{topic}” sadrži vrlo osjetljive podatke. Ograničite pristup samo ovlaštenom timu.",
        ),
    },
    "sr": {
        "name": "Српски",
        "titles": "Статус пријаве|Потврда послодавца|Исплата накнаде|Обрачун накнаде|Активности тражења посла|Саветодавни састанак|Жалба на обуставу|Лекарско уверење|Промена адресе|Банкарски подаци|Привремена зарада|Скраћено радно време|Документи који недостају|Приступ порталу|Одсуство у иностранству|Курс обуке|Разговор за посао|Накнада због несолвентности|Пореско уверење|Двострука уплата|Ново запослење|Брига о деци|Продужетак рока|Одбијена пријава за посао|Самостална делатност|Потврда прилога",
        "bodies": (
            "Поштовани, молим за опште информације о теми „{topic}”. Можете ли да ме упутите на јавне смернице?",
            "Поштовани, имам оперативно питање о теми „{topic}”. Проследите поруку надлежном тиму; не садржи личне податке из предмета.",
            "Поштовани, моје питање се односи на мој лични предмет и тему „{topic}”. Молим за поверљиво поступање и списак потребних докумената.",
            "Поштовани, ова порука о теми „{topic}” садржи веома осетљиве податке. Ограничите приступ само овлашћеном тиму.",
        ),
    },
    "bs": {
        "name": "Bosanski",
        "titles": "Status prijave|Potvrda poslodavca|Isplata naknade|Obračun naknade|Aktivnosti traženja posla|Savjetodavni sastanak|Žalba na obustavu|Ljekarsko uvjerenje|Promjena adrese|Bankovni podaci|Privremena zarada|Skraćeno radno vrijeme|Dokumenti koji nedostaju|Pristup portalu|Odsustvo u inostranstvu|Kurs obuke|Razgovor za posao|Naknada zbog nesolventnosti|Porezna potvrda|Dvostruka uplata|Novo zaposlenje|Briga o djeci|Produženje roka|Odbijena prijava za posao|Samostalna djelatnost|Potvrda priloga",
        "bodies": (
            "Poštovani, molim za opće informacije o temi „{topic}”. Možete li me uputiti na javne smjernice?",
            "Poštovani, imam operativno pitanje o temi „{topic}”. Proslijedite poruku nadležnom timu; ne sadrži lične podatke iz predmeta.",
            "Poštovani, moje pitanje se odnosi na moj lični predmet i temu „{topic}”. Molim za povjerljivo postupanje i spisak potrebnih dokumenata.",
            "Poštovani, ova poruka o temi „{topic}” sadrži veoma osjetljive podatke. Ograničite pristup samo ovlaštenom timu.",
        ),
    },
    "bg": {
        "name": "Български",
        "titles": "Статус на регистрацията|Удостоверение от работодател|Изплащане на обезщетение|Изчисляване на обезщетение|Дейности за търсене на работа|Консултативна среща|Жалба срещу спиране|Медицинско удостоверение|Промяна на адрес|Банкови данни|Междинни доходи|Намалено работно време|Липсващи документи|Достъп до портала|Отсъствие в чужбина|Курс за обучение|Интервю за работа|Обезщетение при несъстоятелност|Данъчно удостоверение|Двойно плащане|Нова работа|Грижи за деца|Удължаване на срока|Отказ за кандидатура за работа|Самостоятелна дейност|Потвърждение за приложенията",
        "bodies": (
            "Здравейте, бих искал/а обща информация за „{topic}“. Можете ли да ме насочите към публичните указания?",
            "Здравейте, имам административен въпрос за „{topic}“. Моля, препратете съобщението до съответния екип; то не съдържа лични данни по преписка.",
            "Здравейте, въпросът ми се отнася до личната ми преписка и „{topic}“. Моля, третирайте го поверително и посочете необходимите документи.",
            "Здравейте, това съобщение за „{topic}“ съдържа много чувствителна информация. Ограничете достъпа до упълномощения екип.",
        ),
    },
    "ro": {
        "name": "Română",
        "titles": "Starea înregistrării|Adeverință de la angajator|Plata indemnizației|Calculul indemnizației|Activități de căutare a unui loc de muncă|Programare de consiliere|Contestație privind suspendarea|Certificat medical|Schimbarea adresei|Date bancare|Venit intermediar|Program de lucru redus|Documente lipsă|Acces la portal|Absență în străinătate|Curs de formare|Interviu de angajare|Indemnizație de insolvabilitate|Adeverință fiscală|Plată dublă|Un nou loc de muncă|Îngrijirea copiilor|Prelungirea termenului|Respingerea candidaturii|Activitate independentă|Confirmarea atașamentelor",
        "bodies": (
            "Bună ziua, doresc informații generale despre „{topic}”. Mă puteți îndruma către informațiile publice?",
            "Bună ziua, am o întrebare administrativă despre „{topic}”. Vă rog să transmiteți mesajul echipei potrivite; nu conține date personale dintr-un dosar.",
            "Bună ziua, întrebarea mea privește dosarul personal și „{topic}”. Vă rog să o tratați confidențial și să-mi comunicați documentele necesare.",
            "Bună ziua, acest mesaj despre „{topic}” conține informații foarte sensibile. Limitați accesul la echipa autorizată.",
        ),
    },
    "hu": {
        "name": "Magyar",
        "titles": "Regisztráció állapota|Munkáltatói igazolás|Ellátás kifizetése|Ellátás kiszámítása|Álláskeresési tevékenységek|Tanácsadási időpont|Fellebbezés a felfüggesztés ellen|Orvosi igazolás|Lakcímváltozás|Banki adatok|Időközi kereset|Rövidített munkaidő|Hiányzó dokumentumok|Portálhozzáférés|Külföldi távollét|Képzési tanfolyam|Állásinterjú|Fizetésképtelenségi kártérítés|Adóigazolás|Kettős kifizetés|Új munkahely|Gyermekfelügyelet|Határidő-hosszabbítás|Álláspályázat elutasítása|Önálló tevékenység|Mellékletek átvételének visszaigazolása",
        "bodies": (
            "Üdvözlöm, általános tájékoztatást szeretnék kérni erről: „{topic}”. Meg tudná adni a nyilvános útmutató elérhetőségét?",
            "Üdvözlöm, adminisztratív kérdésem van erről: „{topic}”. Kérem, továbbítsa az üzenetet az illetékes csapatnak; személyes ügyadatot nem tartalmaz.",
            "Üdvözlöm, kérdésem a személyes ügyemre és erre vonatkozik: „{topic}”. Kérem, kezelje bizalmasan, és jelezze a szükséges dokumentumokat.",
            "Üdvözlöm, ez az üzenet erről: „{topic}” rendkívül érzékeny adatokat tartalmaz. A hozzáférést korlátozza az illetékes ügyintézőkre.",
        ),
    },
    "el": {
        "name": "Ελληνικά",
        "titles": "Κατάσταση εγγραφής|Βεβαίωση εργοδότη|Καταβολή επιδόματος|Υπολογισμός επιδόματος|Ενέργειες αναζήτησης εργασίας|Συνάντηση συμβουλευτικής|Ένσταση κατά της αναστολής|Ιατρική βεβαίωση|Αλλαγή διεύθυνσης|Τραπεζικά στοιχεία|Ενδιάμεσο εισόδημα|Μειωμένο ωράριο εργασίας|Έγγραφα που λείπουν|Πρόσβαση στην πύλη|Απουσία στο εξωτερικό|Εκπαιδευτικό σεμινάριο|Συνέντευξη εργασίας|Αποζημίωση αφερεγγυότητας|Φορολογική βεβαίωση|Διπλή πληρωμή|Νέα εργασία|Φροντίδα παιδιών|Παράταση προθεσμίας|Απόρριψη αίτησης εργασίας|Αυτοαπασχόληση|Επιβεβαίωση συνημμένων",
        "bodies": (
            "Καλημέρα, θα ήθελα γενικές πληροφορίες για το θέμα «{topic}». Μπορείτε να με παραπέμψετε στις δημόσιες οδηγίες;",
            "Καλημέρα, έχω ένα διοικητικό ερώτημα για το θέμα «{topic}». Προωθήστε το μήνυμα στην αρμόδια ομάδα· δεν περιέχει προσωπικά στοιχεία υπόθεσης.",
            "Καλημέρα, το ερώτημά μου αφορά την προσωπική μου υπόθεση και το θέμα «{topic}». Παρακαλώ χειριστείτε το εμπιστευτικά και ενημερώστε με για τα απαιτούμενα έγγραφα.",
            "Καλημέρα, αυτό το μήνυμα για το θέμα «{topic}» περιέχει εξαιρετικά ευαίσθητες πληροφορίες. Περιορίστε την πρόσβαση στην εξουσιοδοτημένη ομάδα.",
        ),
    },
    "tr": {
        "name": "Türkçe",
        "titles": "Kayıt durumu|İşveren belgesi|Ödenek ödemesi|Ödenek hesaplaması|İş arama faaliyetleri|Danışmanlık randevusu|Askıya alma kararına itiraz|Sağlık raporu|Adres değişikliği|Banka bilgileri|Ara kazanç|Kısa çalışma|Eksik belgeler|Portala erişim|Yurt dışı yokluğu|Eğitim kursu|İş görüşmesi|İflas tazminatı|Vergi belgesi|Çift ödeme|Yeni iş|Çocuk bakımı|Süre uzatımı|İş başvurusu reddi|Serbest çalışma|Eklerin alındı teyidi",
        "bodies": (
            "Merhaba, «{topic}» hakkında genel bilgi almak istiyorum. Kamuya açık rehbere yönlendirebilir misiniz?",
            "Merhaba, «{topic}» hakkında idari bir sorum var. Bu mesajı ilgili ekibe iletin; kişisel dosya bilgisi içermiyor.",
            "Merhaba, sorum kişisel dosyam ve «{topic}» ile ilgilidir. Lütfen gizli şekilde inceleyip gereken belgeleri bildirin.",
            "Merhaba, «{topic}» hakkındaki bu ileti çok hassas bilgiler içeriyor. Erişimi yalnızca yetkili dosya ekibiyle sınırlayın.",
        ),
    },
    "ru": {
        "name": "Русский",
        "titles": "Статус регистрации|Справка от работодателя|Выплата пособия|Расчёт пособия|Поиск работы|Консультационная встреча|Обжалование приостановки|Медицинская справка|Смена адреса|Банковские реквизиты|Промежуточный заработок|Сокращённое рабочее время|Недостающие документы|Доступ к порталу|Отсутствие за границей|Учебный курс|Собеседование|Компенсация при неплатёжеспособности|Налоговая справка|Повторный платёж|Новая работа|Уход за ребёнком|Продление срока|Отказ по заявлению о работе|Самозанятость|Подтверждение вложений",
        "bodies": (
            "Здравствуйте, прошу предоставить общую информацию по теме «{topic}». Подскажите, где найти открытые рекомендации.",
            "Здравствуйте, у меня административный вопрос по теме «{topic}». Направьте сообщение в нужную команду; личных данных дела здесь нет.",
            "Здравствуйте, мой вопрос касается моего личного дела и темы «{topic}». Прошу рассмотреть его конфиденциально и сообщить, какие документы нужны.",
            "Здравствуйте, это сообщение по теме «{topic}» содержит особо чувствительные сведения. Ограничьте доступ уполномоченной командой.",
        ),
    },
    "uk": {
        "name": "Українська",
        "titles": "Статус реєстрації|Довідка від роботодавця|Виплата допомоги|Розрахунок допомоги|Пошук роботи|Консультаційна зустріч|Оскарження призупинення|Медична довідка|Зміна адреси|Банківські реквізити|Проміжний заробіток|Скорочений робочий час|Відсутні документи|Доступ до порталу|Відсутність за кордоном|Навчальний курс|Співбесіда|Компенсація у разі неплатоспроможності|Податкова довідка|Подвійна виплата|Нова робота|Догляд за дитиною|Продовження строку|Відмова за заявою на роботу|Самозайнятість|Підтвердження вкладень",
        "bodies": (
            "Вітаю, прошу надати загальну інформацію щодо теми «{topic}». Підкажіть, де знайти відкриті рекомендації.",
            "Вітаю, маю адміністративне запитання щодо теми «{topic}». Передайте повідомлення відповідній команді; особистих даних справи тут немає.",
            "Вітаю, моє запитання стосується моєї особистої справи та теми «{topic}». Прошу розглянути його конфіденційно й повідомити потрібні документи.",
            "Вітаю, це повідомлення щодо теми «{topic}» містить особливо чутливі відомості. Обмежте доступ уповноваженою командою.",
        ),
    },
    "ar": {
        "name": "العربية",
        "titles": "حالة التسجيل|شهادة صاحب العمل|صرف الإعانة|حساب الإعانة|أنشطة البحث عن عمل|موعد الاستشارة|اعتراض على الإيقاف|شهادة طبية|تغيير العنوان|البيانات المصرفية|دخل مؤقت|العمل بدوام مختصر|مستندات ناقصة|الدخول إلى البوابة|غياب خارج البلاد|دورة تدريبية|مقابلة عمل|تعويض الإعسار|شهادة ضريبية|دفعة مكررة|وظيفة جديدة|رعاية الأطفال|تمديد المهلة|رفض طلب وظيفة|عمل مستقل|تأكيد استلام المرفقات",
        "bodies": (
            "مرحبًا، أود الحصول على معلومات عامة حول «{topic}». هل يمكنكم إرشادي إلى التعليمات المتاحة للجمهور؟",
            "مرحبًا، لدي استفسار إداري حول «{topic}». يرجى إحالة الرسالة إلى الفريق المختص؛ فهي لا تتضمن بيانات شخصية لملف.",
            "مرحبًا، يتعلق استفساري بملفي الشخصي وبموضوع «{topic}». يرجى التعامل معه بسرية وإبلاغي بالمستندات المطلوبة.",
            "مرحبًا، تتضمن هذه الرسالة حول «{topic}» معلومات شديدة الحساسية. يرجى قصر الاطلاع عليها على الفريق المخوّل.",
        ),
    },
    "he": {
        "name": "עברית",
        "titles": "סטטוס הרשמה|אישור מעסיק|תשלום קצבה|חישוב קצבה|פעולות חיפוש עבודה|פגישת ייעוץ|ערעור על השעיה|אישור רפואי|שינוי כתובת|פרטי חשבון בנק|הכנסה זמנית|עבודה בהיקף מצומצם|מסמכים חסרים|גישה לפורטל|היעדרות בחו״ל|קורס הכשרה|ראיון עבודה|פיצוי בגין חדלות פירעון|אישור מס|תשלום כפול|עבודה חדשה|סידורי טיפול בילדים|הארכת מועד|דחיית מועמדות לעבודה|עבודה עצמאית|אישור קבלת קבצים מצורפים",
        "bodies": (
            "שלום, אשמח לקבל מידע כללי בנושא „{topic}”. האם תוכלו להפנות אותי להנחיות הפומביות?",
            "שלום, יש לי שאלה תפעולית בנושא „{topic}”. אנא העבירו את ההודעה לצוות המתאים; אין בה פרטים אישיים של תיק.",
            "שלום, שאלתי נוגעת לתיק האישי שלי ולנושא „{topic}”. אנא טפלו בה בסודיות ועדכנו אותי אילו מסמכים נדרשים.",
            "שלום, הודעה זו בנושא „{topic}” כוללת מידע רגיש במיוחד. הגבילו את הגישה לצוות התיקים המורשה בלבד.",
        ),
    },
    "fa": {
        "name": "فارسی",
        "titles": "وضعیت ثبت‌نام|گواهی کارفرما|پرداخت مزایا|محاسبه مزایا|فعالیت‌های جست‌وجوی کار|وقت مشاوره|اعتراض به تعلیق|گواهی پزشکی|تغییر نشانی|اطلاعات بانکی|درآمد موقت|کار با ساعات کاهش‌یافته|مدارک ناقص|دسترسی به درگاه|غیبت در خارج از کشور|دوره آموزشی|مصاحبه شغلی|غرامت ناتوانی مالی|گواهی مالیاتی|پرداخت تکراری|شغل جدید|مراقبت از کودک|تمدید مهلت|رد درخواست شغلی|فعالیت مستقل|تأیید دریافت پیوست‌ها",
        "bodies": (
            "سلام، درباره «{topic}» اطلاعات عمومی می‌خواهم. لطفاً راهنمای عمومی مربوط را به من معرفی کنید.",
            "سلام، درباره «{topic}» یک پرسش اداری دارم. لطفاً پیام را به تیم مربوط ارجاع دهید؛ این پیام اطلاعات شخصی پرونده ندارد.",
            "سلام، پرسش من به پرونده شخصی‌ام و موضوع «{topic}» مربوط است. لطفاً محرمانه رسیدگی کنید و مدارک لازم را اعلام کنید.",
            "سلام، این پیام درباره «{topic}» حاوی اطلاعات بسیار حساس است. دسترسی را به تیم مجاز پرونده محدود کنید.",
        ),
    },
    "ur": {
        "name": "اردو",
        "titles": "رجسٹریشن کی صورتحال|آجر کا سرٹیفکیٹ|الاؤنس کی ادائیگی|الاؤنس کا حساب|ملازمت کی تلاش کی سرگرمیاں|مشاورتی ملاقات|معطلی کے خلاف اپیل|طبی سرٹیفکیٹ|پتے کی تبدیلی|بینک کی تفصیلات|عبوری آمدنی|کم اوقاتِ کار|غائب دستاویزات|پورٹل تک رسائی|بیرونِ ملک غیرحاضری|تربیتی کورس|ملازمت کا انٹرویو|دیوالیہ پن کا معاوضہ|ٹیکس سرٹیفکیٹ|دہری ادائیگی|نئی ملازمت|بچوں کی دیکھ بھال|مدت میں توسیع|ملازمت کی درخواست مسترد|ذاتی کاروبار|منسلک فائلوں کی وصولی کی تصدیق",
        "bodies": (
            "السلام علیکم، مجھے «{topic}» کے بارے میں عمومی معلومات درکار ہیں۔ براہِ کرم متعلقہ عوامی رہنمائی بتا دیں۔",
            "السلام علیکم، «{topic}» کے بارے میں میرا ایک انتظامی سوال ہے۔ براہِ کرم یہ پیغام متعلقہ ٹیم کو بھیجیں؛ اس میں کسی ذاتی کیس کی معلومات نہیں ہیں۔",
            "السلام علیکم، میرا سوال میرے ذاتی کیس اور «{topic}» سے متعلق ہے۔ براہِ کرم اسے خفیہ رکھیں اور مطلوبہ دستاویزات بتا دیں۔",
            "السلام علیکم، «{topic}» کے بارے میں اس پیغام میں نہایت حساس معلومات ہیں۔ رسائی صرف مجاز کیس ٹیم تک محدود رکھیں۔",
        ),
    },
    "hi": {
        "name": "हिन्दी",
        "titles": "पंजीकरण की स्थिति|नियोक्ता प्रमाणपत्र|लाभ भुगतान|लाभ की गणना|नौकरी खोज गतिविधियाँ|परामर्श मुलाक़ात|निलंबन के विरुद्ध अपील|चिकित्सा प्रमाणपत्र|पता बदलना|बैंक विवरण|अंतरिम आय|कम समय का काम|गुम दस्तावेज़|पोर्टल तक पहुँच|विदेश में अनुपस्थिति|प्रशिक्षण पाठ्यक्रम|नौकरी का साक्षात्कार|दिवालियापन मुआवज़ा|कर प्रमाणपत्र|दोहरा भुगतान|नई नौकरी|बच्चों की देखभाल|समय-सीमा बढ़ाना|नौकरी आवेदन अस्वीकृत|स्वरोज़गार|संलग्नकों की प्राप्ति की पुष्टि",
        "bodies": (
            "नमस्ते, मुझे «{topic}» के बारे में सामान्य जानकारी चाहिए। कृपया सार्वजनिक दिशानिर्देश बताएं।",
            "नमस्ते, «{topic}» के बारे में मेरा एक प्रशासनिक प्रश्न है। कृपया यह संदेश सही टीम को भेजें; इसमें किसी व्यक्तिगत मामले की जानकारी नहीं है।",
            "नमस्ते, मेरा प्रश्न मेरे व्यक्तिगत मामले और «{topic}» से संबंधित है। कृपया इसे गोपनीय रखें और आवश्यक दस्तावेज़ बताएं।",
            "नमस्ते, «{topic}» के बारे में इस संदेश में अत्यंत संवेदनशील जानकारी है। पहुँच केवल अधिकृत केस टीम तक सीमित रखें।",
        ),
    },
    "bn": {
        "name": "বাংলা",
        "titles": "নিবন্ধনের অবস্থা|নিয়োগকর্তার সনদ|ভাতার অর্থপ্রদান|ভাতা গণনা|চাকরি খোঁজার কার্যক্রম|পরামর্শের সাক্ষাৎ|স্থগিতাদেশের বিরুদ্ধে আপিল|চিকিৎসা সনদ|ঠিকানা পরিবর্তন|ব্যাংকের তথ্য|অন্তর্বর্তী আয়|স্বল্প সময়ের কাজ|অনুপস্থিত নথি|পোর্টালে প্রবেশ|বিদেশে অনুপস্থিতি|প্রশিক্ষণ কোর্স|চাকরির সাক্ষাৎকার|দেউলিয়া ক্ষতিপূরণ|কর সনদ|দ্বৈত অর্থপ্রদান|নতুন চাকরি|শিশুর যত্ন|সময়সীমা বৃদ্ধি|চাকরির আবেদন প্রত্যাখ্যান|স্বনিয়োজিত কাজ|সংযুক্তি পাওয়ার নিশ্চয়তা",
        "bodies": (
            "নমস্কার, «{topic}» সম্পর্কে সাধারণ তথ্য চাই। অনুগ্রহ করে প্রকাশ্য নির্দেশিকার ঠিকানা জানাবেন?",
            "নমস্কার, «{topic}» সম্পর্কে আমার একটি প্রশাসনিক প্রশ্ন আছে। বার্তাটি সঠিক দলে পাঠান; এতে কোনো ব্যক্তিগত নথির তথ্য নেই।",
            "নমস্কার, আমার প্রশ্নটি আমার ব্যক্তিগত নথি এবং «{topic}» সম্পর্কে। অনুগ্রহ করে গোপনীয়ভাবে দেখুন এবং প্রয়োজনীয় কাগজপত্র জানান।",
            "নমস্কার, «{topic}» সম্পর্কে এই বার্তায় অত্যন্ত সংবেদনশীল তথ্য রয়েছে। প্রবেশাধিকার অনুমোদিত নথি-দলের মধ্যে সীমিত রাখুন।",
        ),
    },
    "ta": {
        "name": "தமிழ்",
        "titles": "பதிவின் நிலை|முதலாளியின் சான்றிதழ்|பயன்தொகை வழங்கல்|பயன்தொகை கணக்கீடு|வேலை தேடும் நடவடிக்கைகள்|ஆலோசனை சந்திப்பு|இடைநீக்கத்திற்கு எதிரான மேல்முறையீடு|மருத்துவச் சான்றிதழ்|முகவரி மாற்றம்|வங்கி விவரங்கள்|இடைக்கால வருமானம்|குறைக்கப்பட்ட வேலை நேரம்|காணாமல் போன ஆவணங்கள்|இணையவாயில் அணுகல்|வெளிநாட்டில் இல்லாமை|பயிற்சி வகுப்பு|வேலை நேர்காணல்|திவால் இழப்பீடு|வரி சான்றிதழ்|இரட்டை கட்டணம்|புதிய வேலை|குழந்தை பராமரிப்பு|காலக்கெடு நீட்டிப்பு|வேலை விண்ணப்ப நிராகரிப்பு|சுயதொழில்|இணைப்புகள் கிடைத்ததற்கான உறுதி",
        "bodies": (
            "வணக்கம், «{topic}» குறித்து பொதுவான தகவல் வேண்டும். பொதுவாகக் கிடைக்கும் வழிகாட்டுதலைச் சுட்டிக்காட்ட முடியுமா?",
            "வணக்கம், «{topic}» குறித்து நிர்வாகக் கேள்வி உள்ளது. இந்தச் செய்தியைப் பொருத்தமான குழுவுக்கு அனுப்பவும்; இதில் தனிப்பட்ட கோப்பு விவரங்கள் இல்லை.",
            "வணக்கம், எனது தனிப்பட்ட கோப்பும் «{topic}» என்ற தலைப்பும் குறித்து கேட்கிறேன். ரகசியமாகக் கையாள்ந்து தேவையான ஆவணங்களைத் தெரிவிக்கவும்.",
            "வணக்கம், «{topic}» குறித்த இந்தச் செய்தியில் மிகுந்த ரகசியமான தகவல்கள் உள்ளன. அங்கீகரிக்கப்பட்ட குழுவினருக்கு மட்டும் அணுகலை வழங்கவும்.",
        ),
    },
    "te": {
        "name": "తెలుగు",
        "titles": "నమోదు స్థితి|యజమాని ధృవీకరణ పత్రం|భత్యం చెల్లింపు|భత్యం లెక్కింపు|ఉద్యోగ అన్వేషణ కార్యకలాపాలు|సలహా సమావేశం|నిలుపుదలపై అప్పీల్|వైద్య ధృవీకరణ పత్రం|చిరునామా మార్పు|బ్యాంకు వివరాలు|మధ్యంతర ఆదాయం|తక్కువ పని సమయం|లేని పత్రాలు|పోర్టల్ ప్రవేశం|విదేశీ గైర్హాజరు|శిక్షణ కోర్సు|ఉద్యోగ ఇంటర్వ్యూ|దివాలా పరిహారం|పన్ను ధృవీకరణ పత్రం|రెండుసార్లు చెల్లింపు|కొత్త ఉద్యోగం|పిల్లల సంరక్షణ|గడువు పొడిగింపు|ఉద్యోగ దరఖాస్తు తిరస్కరణ|స్వయం ఉపాధి|జోడింపుల స్వీకరణ నిర్ధారణ",
        "bodies": (
            "నమస్కారం, «{topic}» గురించి సాధారణ సమాచారం కావాలి. ప్రజలకు అందుబాటులో ఉన్న మార్గదర్శకాన్ని తెలియజేయగలరా?",
            "నమస్కారం, «{topic}» గురించి నాకు పరిపాలనా ప్రశ్న ఉంది. ఈ సందేశాన్ని సరైన బృందానికి పంపండి; ఇందులో వ్యక్తిగత కేసు వివరాలు లేవు.",
            "నమస్కారం, నా వ్యక్తిగత కేసు మరియు «{topic}» గురించి అడుగుతున్నాను. దయచేసి గోప్యంగా పరిశీలించి అవసరమైన పత్రాలను తెలియజేయండి.",
            "నమస్కారం, «{topic}» గురించి ఈ సందేశంలో అత్యంత సున్నితమైన సమాచారం ఉంది. అనుమతించిన కేసు బృందానికి మాత్రమే ప్రవేశం ఇవ్వండి.",
        ),
    },
    "th": {
        "name": "ไทย",
        "titles": "สถานะการลงทะเบียน|หนังสือรับรองจากนายจ้าง|การจ่ายเงินช่วยเหลือ|การคำนวณเงินช่วยเหลือ|กิจกรรมการหางาน|นัดหมายให้คำปรึกษา|อุทธรณ์การระงับสิทธิ|ใบรับรองแพทย์|เปลี่ยนที่อยู่|ข้อมูลธนาคาร|รายได้ระหว่างรับสิทธิ|การทำงานระยะสั้น|เอกสารที่ขาด|การเข้าใช้พอร์ทัล|การไม่อยู่ในประเทศ|หลักสูตรฝึกอบรม|สัมภาษณ์งาน|เงินชดเชยกรณีล้มละลาย|หนังสือรับรองภาษี|การจ่ายเงินซ้ำ|งานใหม่|การดูแลเด็ก|ขยายกำหนดเวลา|การปฏิเสธใบสมัครงาน|การประกอบอาชีพอิสระ|ยืนยันการได้รับไฟล์แนบ",
        "bodies": (
            "สวัสดี ฉันต้องการข้อมูลทั่วไปเกี่ยวกับ «{topic}» ช่วยแนะนำแนวทางที่เผยแพร่ต่อสาธารณะได้ไหม",
            "สวัสดี ฉันมีคำถามด้านการดำเนินงานเกี่ยวกับ «{topic}» โปรดส่งข้อความนี้ให้ทีมที่เกี่ยวข้อง ไม่มีข้อมูลส่วนบุคคลของผู้ยื่นคำขอ",
            "สวัสดี คำถามนี้เกี่ยวข้องกับกรณีส่วนตัวของฉันและ «{topic}» โปรดดำเนินการเป็นความลับและแจ้งเอกสารที่ต้องใช้",
            "สวัสดี ข้อความเกี่ยวกับ «{topic}» นี้มีข้อมูลอ่อนไหวมาก โปรดจำกัดการเข้าถึงเฉพาะทีมที่ได้รับอนุญาต",
        ),
    },
    "vi": {
        "name": "Tiếng Việt",
        "titles": "Tình trạng đăng ký|Giấy xác nhận của chủ lao động|Thanh toán trợ cấp|Tính trợ cấp|Hoạt động tìm việc|Lịch hẹn tư vấn|Khiếu nại quyết định đình chỉ|Giấy chứng nhận y tế|Thay đổi địa chỉ|Thông tin ngân hàng|Thu nhập tạm thời|Làm việc thời gian ngắn|Tài liệu còn thiếu|Truy cập cổng thông tin|Vắng mặt ở nước ngoài|Khóa đào tạo|Phỏng vấn việc làm|Trợ cấp mất khả năng thanh toán|Chứng nhận thuế|Thanh toán trùng lặp|Công việc mới|Sắp xếp chăm sóc trẻ|Gia hạn thời hạn|Đơn xin việc bị từ chối|Hoạt động tự doanh|Xác nhận đã nhận tệp đính kèm",
        "bodies": (
            "Xin chào, tôi muốn hỏi thông tin chung về «{topic}». Bạn có thể hướng dẫn tôi đến tài liệu công khai không?",
            "Xin chào, tôi có câu hỏi về quy trình «{topic}». Vui lòng chuyển thư này đến nhóm phù hợp; thư không chứa dữ liệu cá nhân trong hồ sơ.",
            "Xin chào, câu hỏi của tôi liên quan đến hồ sơ cá nhân và «{topic}». Vui lòng xử lý bảo mật và cho tôi biết các tài liệu cần thiết.",
            "Xin chào, thư này về «{topic}» có chứa thông tin rất nhạy cảm. Vui lòng chỉ cấp quyền truy cập cho nhóm xử lý được ủy quyền.",
        ),
    },
    "id": {
        "name": "Bahasa Indonesia",
        "titles": "Status pendaftaran|Surat keterangan pemberi kerja|Pembayaran tunjangan|Perhitungan tunjangan|Kegiatan pencarian kerja|Janji konsultasi|Banding atas penangguhan|Surat keterangan medis|Perubahan alamat|Informasi rekening bank|Penghasilan sementara|Jam kerja yang dikurangi|Dokumen yang kurang|Akses portal|Ketidakhadiran di luar negeri|Kursus pelatihan|Wawancara kerja|Kompensasi kepailitan|Surat keterangan pajak|Pembayaran ganda|Pekerjaan baru|Pengasuhan anak|Perpanjangan tenggat|Lamaran kerja ditolak|Pekerjaan mandiri|Konfirmasi lampiran diterima",
        "bodies": (
            "Halo, saya ingin meminta informasi umum tentang «{topic}». Bisakah Anda menunjukkan panduan yang tersedia untuk umum?",
            "Halo, saya memiliki pertanyaan administratif tentang «{topic}». Mohon teruskan pesan ini ke tim terkait; pesan ini tidak memuat data pribadi kasus.",
            "Halo, pertanyaan saya berkaitan dengan kasus pribadi dan «{topic}». Mohon tangani secara rahasia dan beri tahu dokumen yang diperlukan.",
            "Halo, pesan tentang «{topic}» ini berisi informasi yang sangat sensitif. Batasi akses hanya kepada tim kasus yang berwenang.",
        ),
    },
    "ja": {
        "name": "日本語",
        "titles": "登録状況|雇用主証明書|給付金の支払い|給付金の計算|求職活動|相談予約|支給停止への異議申立て|診断書|住所変更|銀行口座情報|中間収入|短時間勤務|不足書類|ポータルへのアクセス|国外への不在|研修コース|採用面接|倒産補償|税務証明書|二重振込|新しい仕事|保育の手配|期限延長|求人への応募却下|自営業|添付ファイル受領確認",
        "bodies": (
            "こんにちは。「{topic}」について一般的な情報を知りたいです。公開されている案内をご紹介いただけますか。",
            "こんにちは。「{topic}」について手続き上の質問があります。個人案件の情報は含まれていませんので、担当チームへ転送してください。",
            "こんにちは。個人の案件と「{topic}」について問い合わせます。機密として取り扱い、必要書類をお知らせください。",
            "こんにちは。この「{topic}」に関するメールには非常に機密性の高い情報が含まれます。アクセスを許可された担当チームに限定してください。",
        ),
    },
    "zh": {
        "name": "中文（简体）",
        "titles": "登记状态|雇主证明|补助金付款|补助金计算|求职活动|咨询预约|对停发决定提出申诉|医疗证明|更改地址|银行账户信息|临时收入|短时工作|缺少的文件|门户网站访问|境外缺席|培训课程|工作面试|破产补偿|税务证明|重复付款|新工作|儿童照护安排|延长期限|求职申请被拒|自雇活动|确认收到附件",
        "bodies": (
            "您好，我想了解有关“{topic}”的一般信息。请问可以指引我查看公开指南吗？",
            "您好，我有一个关于“{topic}”的业务流程问题。请将此邮件转交给相关团队；邮件不含个人案件资料。",
            "您好，我的问题涉及我的个人档案和“{topic}”。请按保密事项处理，并告知我需要提交哪些文件。",
            "您好，这封关于“{topic}”的邮件包含高度敏感信息。请将访问权限限制在获授权的案件团队。",
        ),
    },
    "ko": {
        "name": "한국어",
        "titles": "등록 상태|고용주 확인서|수당 지급|수당 계산|구직 활동|상담 예약|지급 정지에 대한 이의 신청|진단서|주소 변경|은행 정보|중간 소득|단축 근무|누락된 서류|포털 접속|해외 부재|교육 과정|취업 면접|지급불능 보상|세금 증명서|중복 지급|새 직장|보육 계획|기한 연장|입사 지원 거절|자영업|첨부 파일 수신 확인",
        "bodies": (
            "안녕하세요. «{topic}»에 관한 일반 정보를 알고 싶습니다. 공개 안내를 확인할 수 있도록 안내해 주시겠어요?",
            "안녕하세요. «{topic}»에 관한 행정 절차 문의가 있습니다. 개인 사건 정보는 포함되어 있지 않으니 담당 팀으로 전달해 주세요.",
            "안녕하세요. 제 개인 사건과 «{topic}»에 관해 문의드립니다. 기밀로 처리해 주시고 필요한 서류를 알려 주세요.",
            "안녕하세요. «{topic}»에 관한 이 메일에는 매우 민감한 정보가 포함되어 있습니다. 승인된 담당 팀만 접근할 수 있도록 제한해 주세요.",
        ),
    },
}

def _validated_titles(language: str, data: dict) -> list[str]:
    titles = data["titles"].split("|")
    if len(titles) != len(TOPICS):
        raise ValueError(
            f"{language} has {len(titles)} topic titles; expected {len(TOPICS)}"
        )
    if len(set(titles)) != len(titles):
        raise ValueError(f"{language} contains duplicate topic titles")
    if len(data["bodies"]) != len(CLASSIFICATIONS):
        raise ValueError(f"{language} must define one body template per class")
    return titles


def generate_emails(output_dir: Path) -> int:
    """Write .eml messages and a code-to-content manifest; return file count."""
    manifest_path = output_dir / "manifest.csv"
    output_dir.mkdir(parents=True, exist_ok=True)
    base_date = datetime(2025, 6, 1, 9, 0, tzinfo=timezone.utc)
    rows = []

    for language, data in LANGUAGES.items():
        titles = _validated_titles(language, data)
        language_dir = output_dir / language
        language_dir.mkdir(parents=True, exist_ok=True)
        for index, (topic, subject, classification_code) in enumerate(
            zip(TOPICS, titles, TOPIC_CLASSES, strict=True), start=1
        ):
            digest = hashlib.sha256(
                f"{language}:{index}:{classification_code}".encode("utf-8")
            ).hexdigest()[:6]
            filename = (
                f"mail_T{index:02d}_{classification_code}_{digest}.eml"
            )
            message = EmailMessage(policy=SMTP.clone(linesep="\n"))
            message["From"] = f"triage@{language}.example"
            message["To"] = f"inbox@{language}.example"
            message["Date"] = format_datetime(
                base_date + timedelta(days=index)
            )
            message["Message-ID"] = (
                f"<{language}-triage-{index:03d}@fixtures.example>"
            )
            message["Subject"] = subject
            message["X-Fixture-Language"] = language
            message["X-Triage-Topic-Code"] = f"T{index:02d}"
            message["X-Triage-Classification-Code"] = classification_code
            message.set_content(
                data["bodies"][int(classification_code[1])].format(topic=subject)
            )
            (language_dir / filename).write_bytes(message.as_bytes())
            rows.append(
                {
                    "file": f"{language}/{filename}",
                    "language_code": language,
                    "language": data["name"],
                    "topic_code": f"T{index:02d}",
                    "topic": topic,
                    "subject": subject,
                    "classification_code": classification_code,
                    "classification": CLASSIFICATIONS[classification_code],
                }
            )

    with manifest_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=list(rows[0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).parent / "email_triage",
        help="Directory for generated language folders and the mapping manifest",
    )
    args = parser.parse_args()
    count = generate_emails(args.output_dir)
    print(f"Generated {count} email fixtures in {args.output_dir}")


if __name__ == "__main__":
    main()
