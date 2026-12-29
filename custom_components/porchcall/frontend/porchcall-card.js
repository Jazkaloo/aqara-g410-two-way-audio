/* porchcall-card - two-way audio for the Aqara Doorbell Camera Hub G410 in Home Assistant
 *
 * You hear the visitor and the doorbell plays your voice, at the same time. Also works away from home
 * when Home Assistant provides a TURN server (web_rtc/ice_servers).
 * Tap = start, tap again = stop. Stops by itself after max_seconds, when the app goes to the
 * background or when the card leaves the screen.
 *
 * MIT License, see LICENSE. Based on klingel-sprechen-card.js, Copyright (c) 2026 Manama2011,
 * github.com/Manama2011/aqara-g400-g410-gegensprechen
 * Developed by Jazkaloo and Claude (Anthropic).
 *
 * type: custom:porchcall-card
 * camera: camera.front_door        # camera entity with the sound of the visitor
 * stream: porchcall                # name of the stream in go2rtc.yaml
 * name: Talk to the visitor        # optional
 * language: en                     # optional, default is the language of your Home Assistant profile
 * max_seconds: 60                  # 5 to 170
 * damping: true                    # reduce howling and the echo of your own voice
 * show_level: false                # show the level of the visitor (troubleshooting), with ↓ while echo is reduced
 * assistant: true                  # show the on/off button of the assistant, if you chose one in the integration
 * timer: timer.doorbell_view       # optional: (re)started when a call connects
 */
/*TEXT*/
const KEYS = ["name", "tapTalk", "tapStop", "tapCancel", "live", "connecting", "noMic", "allowMic", "micFailed", "unreachable", "lost", "deaf", "restoring"];
const TEXT = {
  "en": ["Talk to the visitor", "Tap to talk", "Tap to stop", "Tap to cancel", "They can hear you", "Connecting…", "Microphone not available: open Home Assistant over https", "Allow the app to use the microphone", "Could not start the microphone", "Doorbell not reachable", "Connection lost", "You cannot hear the visitor", "Restoring the visitor's sound"],
  "bg": ["Говорете с посетителя", "Докоснете, за да говорите", "Докоснете, за да спрете", "Докоснете, за да откажете", "Чуват ви", "Свързване…", "Микрофонът не е достъпен: отворете Home Assistant през https", "Разрешете на приложението да използва микрофона", "Микрофонът не можа да се включи", "Звънецът не е достъпен", "Връзката е прекъсната", "Не чувате посетителя", "Възстановяване на звука от посетителя"],
  "bs": ["Razgovor s posjetiocem", "Dodirnite za govor", "Dodirnite za kraj", "Dodirnite za otkazivanje", "Čuju vas", "Povezivanje…", "Mikrofon nije dostupan: otvorite Home Assistant putem https", "Dozvolite aplikaciji korištenje mikrofona", "Mikrofon se nije mogao pokrenuti", "Zvono nije dostupno", "Veza je prekinuta", "Ne čujete posjetioca", "Vraćanje zvuka posjetioca"],
  "ca": ["Parla amb el visitant", "Toca per parlar", "Toca per aturar", "Toca per cancel·lar", "Et poden sentir", "S'està connectant…", "Micròfon no disponible: obre Home Assistant per https", "Permet que l'aplicació utilitzi el micròfon", "No s'ha pogut iniciar el micròfon", "Timbre no accessible", "Connexió perduda", "No pots sentir el visitant", "S'està restablint el so del visitant"],
  "cs": ["Mluvit s návštěvníkem", "Klepnutím začnete mluvit", "Klepnutím ukončíte", "Klepnutím zrušíte", "Je vás slyšet", "Připojování…", "Mikrofon není dostupný: otevřete Home Assistant přes https", "Povolte aplikaci používat mikrofon", "Mikrofon se nepodařilo spustit", "Zvonek není dostupný", "Spojení bylo přerušeno", "Návštěvníka neslyšíte", "Obnovuje se zvuk návštěvníka"],
  "cy": ["Siarad â'r ymwelydd", "Tapiwch i siarad", "Tapiwch i orffen", "Tapiwch i ganslo", "Maen nhw'n eich clywed", "Yn cysylltu…", "Nid yw'r meicroffon ar gael: agorwch Home Assistant dros https", "Caniatewch i'r ap ddefnyddio'r meicroffon", "Methwyd cychwyn y meicroffon", "Methu cyrraedd cloch y drws", "Collwyd y cysylltiad", "Nid ydych yn clywed yr ymwelydd", "Yn adfer sain yr ymwelydd"],
  "da": ["Tal med den besøgende", "Tryk for at tale", "Tryk for at stoppe", "Tryk for at annullere", "Du kan høres", "Forbinder…", "Mikrofonen er ikke tilgængelig: åbn Home Assistant via https", "Giv appen adgang til mikrofonen", "Mikrofonen kunne ikke startes", "Dørklokken kan ikke nås", "Forbindelsen blev afbrudt", "Du kan ikke høre den besøgende", "Genopretter lyden fra den besøgende"],
  "de": ["Mit dem Besucher sprechen", "Zum Sprechen tippen", "Zum Beenden tippen", "Zum Abbrechen tippen", "Du bist zu hören", "Verbinden…", "Mikrofon nicht verfügbar: Home Assistant über https öffnen", "Erlaube der App den Zugriff auf das Mikrofon", "Mikrofon konnte nicht gestartet werden", "Türklingel nicht erreichbar", "Verbindung unterbrochen", "Du kannst den Besucher nicht hören", "Ton des Besuchers wird wiederhergestellt"],
  "el": ["Μιλήστε στον επισκέπτη", "Πατήστε για να μιλήσετε", "Πατήστε για τερματισμό", "Πατήστε για ακύρωση", "Σας ακούν", "Σύνδεση…", "Το μικρόφωνο δεν είναι διαθέσιμο: ανοίξτε το Home Assistant μέσω https", "Επιτρέψτε στην εφαρμογή να χρησιμοποιεί το μικρόφωνο", "Δεν ήταν δυνατή η εκκίνηση του μικροφώνου", "Το κουδούνι δεν είναι προσβάσιμο", "Η σύνδεση χάθηκε", "Δεν ακούτε τον επισκέπτη", "Επαναφορά του ήχου του επισκέπτη"],
  "es": ["Hablar con el visitante", "Toca para hablar", "Toca para terminar", "Toca para cancelar", "Te están oyendo", "Conectando…", "Micrófono no disponible: abre Home Assistant por https", "Permite que la aplicación use el micrófono", "No se pudo iniciar el micrófono", "Timbre no accesible", "Conexión perdida", "No puedes oír al visitante", "Restableciendo el sonido del visitante"],
  "et": ["Räägi külalisega", "Puuduta rääkimiseks", "Puuduta lõpetamiseks", "Puuduta tühistamiseks", "Sind on kuulda", "Ühendamine…", "Mikrofon pole saadaval: ava Home Assistant https kaudu", "Luba rakendusel mikrofoni kasutada", "Mikrofoni ei õnnestunud käivitada", "Uksekell pole kättesaadav", "Ühendus katkes", "Sa ei kuule külalist", "Külalise heli taastamine"],
  "eu": ["Hitz egin bisitariarekin", "Sakatu hitz egiteko", "Sakatu gelditzeko", "Sakatu bertan behera uzteko", "Entzuten zaituzte", "Konektatzen…", "Mikrofonoa ez dago erabilgarri: ireki Home Assistant https bidez", "Eman aplikazioari mikrofonoa erabiltzeko baimena", "Ezin izan da mikrofonoa abiarazi", "Txirrina ez dago eskuragarri", "Konexioa galdu da", "Ezin duzu bisitaria entzun", "Bisitariaren soinua berrezartzen"],
  "fi": ["Puhu vierailijalle", "Puhu napauttamalla", "Lopeta napauttamalla", "Peruuta napauttamalla", "Sinut kuullaan", "Yhdistetään…", "Mikrofoni ei ole käytettävissä: avaa Home Assistant https-yhteydellä", "Salli sovelluksen käyttää mikrofonia", "Mikrofonia ei voitu käynnistää", "Ovikelloon ei saada yhteyttä", "Yhteys katkesi", "Et kuule vierailijaa", "Palautetaan vierailijan ääntä"],
  "fr": ["Parler au visiteur", "Toucher pour parler", "Toucher pour arrêter", "Toucher pour annuler", "On vous entend", "Connexion…", "Micro indisponible : ouvrez Home Assistant en https", "Autorisez l'application à utiliser le micro", "Impossible de démarrer le micro", "Sonnette injoignable", "Connexion perdue", "Vous n'entendez pas le visiteur", "Rétablissement du son du visiteur"],
  "fy": ["Praat mei de besiker", "Tik om te praten", "Tik om te stopjen", "Tik om ôf te brekken", "Do bist te hearren", "Ferbine…", "Mikrofoan net beskikber: iepenje Home Assistant fia https", "Jou de app tagong ta de mikrofoan", "Mikrofoan starte mislearre", "Doarbel net te berikken", "Ferbining ferbrutsen", "Do hearst de besiker net", "Lûd fan de besiker wurdt wersteld"],
  "ga": ["Labhair leis an gcuairteoir", "Tapáil chun labhairt", "Tapáil chun stopadh", "Tapáil chun cealú", "Tá tú le cloisteáil", "Ag nascadh…", "Níl an micreafón ar fáil: oscail Home Assistant trí https", "Tabhair cead don aip an micreafón a úsáid", "Níorbh fhéidir an micreafón a thosú", "Ní féidir teagmháil a dhéanamh leis an gcloigín dorais", "Cailleadh an nasc", "Ní chloiseann tú an cuairteoir", "Fuaim an chuairteora á hathbhunú"],
  "gl": ["Falar co visitante", "Toca para falar", "Toca para parar", "Toca para cancelar", "Estante oíndo", "Conectando…", "Micrófono non dispoñible: abre Home Assistant por https", "Permite que a aplicación use o micrófono", "Non se puido iniciar o micrófono", "Timbre non accesible", "Conexión perdida", "Non podes oír o visitante", "Restablecendo o son do visitante"],
  "gsw": ["Mit em Bsuecher rede", "Zum Rede tippe", "Zum Ufhöre tippe", "Zum Abbräche tippe", "Mer ghört di", "Verbinde…", "Mikrofon nöd verfüegbar: Home Assistant über https uftue", "Erlaub de App s Mikrofon z bruuche", "Mikrofon het nöd chönne gstartet werde", "Türglogge nöd erreichbar", "Verbindig abbroche", "Du ghörsch de Bsuecher nöd", "Ton vom Bsuecher wird wiederhergstellt"],
  "hr": ["Razgovor s posjetiteljem", "Dodirnite za govor", "Dodirnite za kraj", "Dodirnite za odustajanje", "Čuju vas", "Povezivanje…", "Mikrofon nije dostupan: otvorite Home Assistant putem https", "Dopustite aplikaciji korištenje mikrofona", "Mikrofon se nije mogao pokrenuti", "Zvono nije dostupno", "Veza je prekinuta", "Ne čujete posjetitelja", "Vraćanje zvuka posjetitelja"],
  "hu": ["Beszélgetés a látogatóval", "Koppintson a beszédhez", "Koppintson a befejezéshez", "Koppintson a megszakításhoz", "Önt hallják", "Csatlakozás…", "A mikrofon nem érhető el: nyissa meg a Home Assistantot https-en keresztül", "Engedélyezze az alkalmazásnak a mikrofon használatát", "Nem sikerült elindítani a mikrofont", "A csengő nem érhető el", "A kapcsolat megszakadt", "Nem hallja a látogatót", "A látogató hangjának helyreállítása"],
  "hy": ["Խոսել այցելուի հետ", "Հպեք՝ խոսելու համար", "Հպեք՝ ավարտելու համար", "Հպեք՝ չեղարկելու համար", "Ձեզ լսում են", "Միացում…", "Խոսափողը հասանելի չէ. բացեք Home Assistant-ը https-ով", "Թույլ տվեք հավելվածին օգտագործել խոսափողը", "Չհաջողվեց միացնել խոսափողը", "Դռան զանգը հասանելի չէ", "Կապն ընդհատվեց", "Դուք չեք լսում այցելուին", "Այցելուի ձայնի վերականգնում"],
  "is": ["Tala við gestinn", "Ýttu til að tala", "Ýttu til að hætta", "Ýttu til að hætta við", "Það heyrist í þér", "Tengist…", "Hljóðnemi ekki tiltækur: opnaðu Home Assistant með https", "Leyfðu forritinu að nota hljóðnemann", "Ekki tókst að ræsa hljóðnemann", "Ekki næst samband við dyrabjölluna", "Tenging rofnaði", "Þú heyrir ekki í gestinum", "Endurheimti hljóð frá gestinum"],
  "it": ["Parla con il visitatore", "Tocca per parlare", "Tocca per terminare", "Tocca per annullare", "Ti sentono", "Connessione…", "Microfono non disponibile: apri Home Assistant tramite https", "Consenti all'app di usare il microfono", "Impossibile avviare il microfono", "Campanello non raggiungibile", "Connessione persa", "Non senti il visitatore", "Ripristino dell'audio del visitatore"],
  "ka": ["სტუმართან საუბარი", "შეეხეთ სალაპარაკოდ", "შეეხეთ დასასრულებლად", "შეეხეთ გასაუქმებლად", "თქვენი ხმა ისმის", "დაკავშირება…", "მიკროფონი მიუწვდომელია: გახსენით Home Assistant https-ით", "მიეცით აპს მიკროფონის გამოყენების უფლება", "მიკროფონის ჩართვა ვერ მოხერხდა", "კარის ზარი მიუწვდომელია", "კავშირი გაწყდა", "სტუმრის ხმა არ გესმით", "სტუმრის ხმის აღდგენა"],
  "lb": ["Mam Besucher schwätzen", "Tippe fir ze schwätzen", "Tippe fir opzehalen", "Tippe fir ofzebriechen", "Du bass ze héieren", "Verbannen…", "Mikro net disponibel: maach Home Assistant iwwer https op", "Erlaab der App de Mikro ze benotzen", "De Mikro konnt net gestart ginn", "Dierschell net erreechbar", "Verbindung ënnerbrach", "Du héiers de Besucher net", "Toun vum Besucher gëtt erëmhiergestallt"],
  "lt": ["Kalbėti su lankytoju", "Palieskite, kad kalbėtumėte", "Palieskite, kad baigtumėte", "Palieskite, kad atšauktumėte", "Jus girdi", "Jungiamasi…", "Mikrofonas nepasiekiamas: atidarykite Home Assistant per https", "Leiskite programėlei naudoti mikrofoną", "Nepavyko įjungti mikrofono", "Durų skambutis nepasiekiamas", "Ryšys nutrūko", "Jūs negirdite lankytojo", "Atkuriamas lankytojo garsas"],
  "lv": ["Runāt ar apmeklētāju", "Pieskarieties, lai runātu", "Pieskarieties, lai beigtu", "Pieskarieties, lai atceltu", "Jūs var dzirdēt", "Notiek savienošana…", "Mikrofons nav pieejams: atveriet Home Assistant, izmantojot https", "Atļaujiet lietotnei izmantot mikrofonu", "Neizdevās ieslēgt mikrofonu", "Durvju zvans nav sasniedzams", "Savienojums zudis", "Jūs nedzirdat apmeklētāju", "Atjauno apmeklētāja skaņu"],
  "mk": ["Разговарај со посетителот", "Допри за зборување", "Допри за крај", "Допри за откажување", "Те слушаат", "Се поврзува…", "Микрофонот не е достапен: отвори Home Assistant преку https", "Дозволи апликацијата да го користи микрофонот", "Микрофонот не можеше да се вклучи", "Ѕвончето не е достапно", "Врската е прекината", "Не го слушаш посетителот", "Се враќа звукот на посетителот"],
  "nb": ["Snakk med den besøkende", "Trykk for å snakke", "Trykk for å stoppe", "Trykk for å avbryte", "Du kan høres", "Kobler til…", "Mikrofonen er ikke tilgjengelig: åpne Home Assistant via https", "Gi appen tilgang til mikrofonen", "Kunne ikke starte mikrofonen", "Får ikke kontakt med ringeklokken", "Forbindelsen ble brutt", "Du hører ikke den besøkende", "Gjenoppretter lyden fra den besøkende"],
  "nl": ["Praat met de bezoeker", "Tik om te praten", "Tik om te stoppen", "Tik om af te breken", "Je bent te horen", "Verbinden…", "Microfoon niet beschikbaar: open Home Assistant via https", "Geef de app toegang tot de microfoon", "Microfoon starten mislukt", "Deurbel niet bereikbaar", "Verbinding weggevallen", "Je hoort de bezoeker niet", "Geluid van de bezoeker herstellen"],
  "nn": ["Snakk med den besøkjande", "Trykk for å snakke", "Trykk for å stoppe", "Trykk for å avbryte", "Du kan høyrast", "Koplar til…", "Mikrofonen er ikkje tilgjengeleg: opne Home Assistant via https", "Gje appen tilgang til mikrofonen", "Klarte ikkje å starte mikrofonen", "Får ikkje kontakt med ringjeklokka", "Sambandet vart brote", "Du høyrer ikkje den besøkjande", "Gjenopprettar lyden frå den besøkjande"],
  "pl": ["Porozmawiaj z gościem", "Dotknij, aby mówić", "Dotknij, aby zakończyć", "Dotknij, aby anulować", "Słychać Cię", "Łączenie…", "Mikrofon niedostępny: otwórz Home Assistant przez https", "Zezwól aplikacji na używanie mikrofonu", "Nie udało się uruchomić mikrofonu", "Dzwonek jest nieosiągalny", "Utracono połączenie", "Nie słyszysz gościa", "Przywracanie dźwięku gościa"],
  "pt": ["Falar com o visitante", "Toque para falar", "Toque para parar", "Toque para cancelar", "Estão a ouvi-lo", "A ligar…", "Microfone não disponível: abra o Home Assistant por https", "Permita que a aplicação use o microfone", "Não foi possível iniciar o microfone", "Campainha inacessível", "Ligação perdida", "Não consegue ouvir o visitante", "A restabelecer o som do visitante"],
  "ro": ["Vorbește cu vizitatorul", "Atinge pentru a vorbi", "Atinge pentru a opri", "Atinge pentru a anula", "Ești auzit", "Se conectează…", "Microfon indisponibil: deschide Home Assistant prin https", "Permite aplicației să folosească microfonul", "Microfonul nu a putut fi pornit", "Soneria nu poate fi contactată", "Conexiune pierdută", "Nu îl poți auzi pe vizitator", "Se restabilește sunetul vizitatorului"],
  "ru": ["Поговорить с посетителем", "Нажмите, чтобы говорить", "Нажмите, чтобы закончить", "Нажмите, чтобы отменить", "Вас слышно", "Подключение…", "Микрофон недоступен: откройте Home Assistant по https", "Разрешите приложению использовать микрофон", "Не удалось включить микрофон", "Дверной звонок недоступен", "Соединение потеряно", "Вы не слышите посетителя", "Восстановление звука посетителя"],
  "sk": ["Hovoriť s návštevníkom", "Ťuknutím začnete hovoriť", "Ťuknutím ukončíte", "Ťuknutím zrušíte", "Počuť vás", "Pripája sa…", "Mikrofón nie je dostupný: otvorte Home Assistant cez https", "Povoľte aplikácii používať mikrofón", "Mikrofón sa nepodarilo spustiť", "Zvonček nie je dostupný", "Spojenie sa prerušilo", "Návštevníka nepočujete", "Obnovuje sa zvuk návštevníka"],
  "sl": ["Pogovor z obiskovalcem", "Tapnite za govor", "Tapnite za konec", "Tapnite za preklic", "Slišijo vas", "Povezovanje…", "Mikrofon ni na voljo: odprite Home Assistant prek https", "Dovolite aplikaciji uporabo mikrofona", "Mikrofona ni bilo mogoče zagnati", "Zvonec ni dosegljiv", "Povezava je prekinjena", "Obiskovalca ne slišite", "Obnavljanje zvoka obiskovalca"],
  "sq": ["Fol me vizitorin", "Prek për të folur", "Prek për ta ndalur", "Prek për ta anuluar", "Të dëgjojnë", "Po lidhet…", "Mikrofoni nuk është i disponueshëm: hap Home Assistant me https", "Lejo aplikacionin të përdorë mikrofonin", "Mikrofoni nuk u ndez dot", "Zilja e derës nuk është e arritshme", "Lidhja u ndërpre", "Nuk e dëgjon vizitorin", "Po rikthehet zëri i vizitorit"],
  "sr": ["Разговор са посетиоцем", "Додирните за говор", "Додирните за крај", "Додирните за отказивање", "Чују вас", "Повезивање…", "Микрофон није доступан: отворите Home Assistant преко https", "Дозволите апликацији да користи микрофон", "Микрофон није могао да се покрене", "Звоно није доступно", "Веза је прекинута", "Не чујете посетиоца", "Враћање звука посетиоца"],
  "sr-Latn": ["Razgovor sa posetiocem", "Dodirnite za govor", "Dodirnite za kraj", "Dodirnite za otkazivanje", "Čuju vas", "Povezivanje…", "Mikrofon nije dostupan: otvorite Home Assistant preko https", "Dozvolite aplikaciji da koristi mikrofon", "Mikrofon nije mogao da se pokrene", "Zvono nije dostupno", "Veza je prekinuta", "Ne čujete posetioca", "Vraćanje zvuka posetioca"],
  "sv": ["Prata med besökaren", "Tryck för att prata", "Tryck för att sluta", "Tryck för att avbryta", "Du hörs", "Ansluter…", "Mikrofonen är inte tillgänglig: öppna Home Assistant via https", "Ge appen tillgång till mikrofonen", "Det gick inte att starta mikrofonen", "Dörrklockan kan inte nås", "Anslutningen bröts", "Du hör inte besökaren", "Återställer ljudet från besökaren"],
  "tr": ["Ziyaretçiyle konuş", "Konuşmak için dokunun", "Bitirmek için dokunun", "İptal etmek için dokunun", "Sesiniz duyuluyor", "Bağlanıyor…", "Mikrofon kullanılamıyor: Home Assistant'ı https üzerinden açın", "Uygulamanın mikrofonu kullanmasına izin verin", "Mikrofon başlatılamadı", "Kapı ziline ulaşılamıyor", "Bağlantı kesildi", "Ziyaretçiyi duyamıyorsunuz", "Ziyaretçinin sesi geri getiriliyor"],
  "uk": ["Поговорити з відвідувачем", "Торкніться, щоб говорити", "Торкніться, щоб завершити", "Торкніться, щоб скасувати", "Вас чути", "Підключення…", "Мікрофон недоступний: відкрийте Home Assistant через https", "Дозвольте застосунку використовувати мікрофон", "Не вдалося ввімкнути мікрофон", "Дверний дзвінок недоступний", "З'єднання втрачено", "Ви не чуєте відвідувача", "Відновлення звуку відвідувача"],
};
/*END*/

class PorchCallCard extends HTMLElement {
  setConfig(config) {
    this._c = { stream: 'porchcall', max_seconds: 60, damping: true, ...config };
    this._max = Math.min(Math.max(Number(this._c.max_seconds) || 60, 5), 170);
    if (!this.shadowRoot) this._build();
    if (!this._session) this._show('off');
    this._showAssistant();
  }

  /* STUN and TURN servers from Home Assistant; without them it only works on your own network. */
  async _servers() {
    try { return (await this._hass.callWS({ type: 'web_rtc/ice_servers' })) || []; } catch (e) { return []; }
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first && this.shadowRoot && !this._session) this._show('off');   // now the language is known
    if (this.shadowRoot) this._showAssistant();
  }

  /* The switch of the integration that belongs to this doorbell. */
  _findSwitch() {
    const states = this._hass?.states;
    if (!states || this._c.assistant === false) return undefined;
    const fits = (state) => state?.attributes.porchcall_stream === this._c.stream;
    if (!fits(states[this._switch]) && !(Date.now() < this._searched + 5000)) {
      this._searched = Date.now();
      this._switch = Object.keys(states).find((id) => id.startsWith('switch.') && fits(states[id]));
    }
    return fits(states[this._switch]) ? states[this._switch] : undefined;
  }

  /* The camera of the integration for this doorbell, if it found the one with the stream. */
  _directCamera() {
    const states = this._hass?.states || {};
    return Object.keys(states).find((id) => id.startsWith('camera.') && states[id].state !== 'unavailable'
      && states[id].attributes.porchcall_stream === this._c.stream);
  }

  _showAssistant() {
    const state = this._findSwitch(), button = this.shadowRoot.querySelector('.assistant');
    button.hidden = !state;
    if (!state) return;
    const on = state.state === 'on';
    button.classList.toggle('active', on);
    button.disabled = state.state === 'unavailable';
    button.setAttribute('aria-checked', String(on));
    button.setAttribute('aria-label', state.attributes.friendly_name || 'PorchCall');
    button.querySelector('ha-icon').setAttribute('icon', on ? 'mdi:account-voice' : 'mdi:account-voice-off');
    button.querySelector('.who').textContent = state.attributes.assistant || '';
  }

  static getStubConfig() { return { camera: '' }; }

  static getConfigForm() {
    return {
      schema: [
        { name: 'camera', selector: { entity: { domain: 'camera' } } },
        { name: 'name', selector: { text: {} } },
        { name: 'assistant', default: true, selector: { boolean: {} } },
        { name: 'timer', selector: { entity: { domain: 'timer' } } },
        { name: 'stream', selector: { text: {} } },
        { name: 'max_seconds', selector: { number: { min: 5, max: 170, mode: 'box' } } },
        { name: 'damping', default: true, selector: { boolean: {} } },
        { name: 'show_level', selector: { boolean: {} } },
      ],
    };
  }

  _t(key) {
    const lang = String(this._c.language || this._hass?.locale?.language || this._hass?.language || 'en');
    const text = TEXT[lang] || TEXT[lang.split('-')[0]] || TEXT.en;
    return text[KEYS.indexOf(key)];
  }

  getCardSize() { return 1; }
  getGridOptions() { return { columns: 'full', rows: 1 }; }

  connectedCallback() {
    this._onHide = () => { if (document.visibilityState === 'hidden') this._stop(); };
    document.addEventListener('visibilitychange', this._onHide);
  }

  disconnectedCallback() {
    document.removeEventListener('visibilitychange', this._onHide);
    this._stop();
  }

  _build() {
    this.attachShadow({ mode: 'open' }).innerHTML = `
      <style>
        :host { display: block; height: 100%; }
        .row { display: flex; gap: 8px; height: 100%; }
        button { all: unset; box-sizing: border-box; display: flex; align-items: center; gap: 12px; flex: 1; min-width: 0;
          height: 100%; min-height: 56px; padding: 8px 16px 8px 10px; cursor: pointer;
          border-radius: var(--ha-card-border-radius, 12px); color: var(--primary-text-color);
          background: var(--ha-card-background, var(--card-background-color)); -webkit-tap-highlight-color: transparent; }
        button:focus-visible { outline: 2px solid var(--primary-color); }
        .dot { flex: none; width: 40px; height: 40px; border-radius: 50%; display: flex; align-items: center;
          justify-content: center; background: rgba(30, 136, 229, .22); color: #1e88e5; }
        .assistant { flex: none; flex-direction: column; justify-content: center; gap: 2px; width: 72px; padding: 4px;
          color: var(--secondary-text-color); }
        .assistant[hidden] { display: none; }
        .assistant.active { background: rgba(30, 136, 229, .22); color: #1e88e5; }
        .who { font-size: 12px; max-width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .title { font-weight: 600; font-size: 15px; }
        .info { font-size: 12px; opacity: .8; }
        .on { background: rgba(229, 57, 53, .3); }
        .on .dot { background: #e53935; color: #fff; }
        .busy .dot { opacity: .5; }
        .error .dot { background: rgba(251, 140, 0, .3); color: #fb8c00; }
      </style>
      <div class="row"><button type="button"><span class="dot"><ha-icon></ha-icon></span>
        <span><div class="title"></div><div class="info" aria-live="polite"></div></span></button>
      <button type="button" class="assistant" role="switch" hidden><ha-icon></ha-icon><span class="who"></span></button></div>`;
    this.shadowRoot.querySelector('button').addEventListener('click', () => (this._session ? this._stop() : this._start()));
    this.shadowRoot.querySelector('.assistant').addEventListener('click', () => {
      if (this._findSwitch()) this._hass.callService('switch', 'toggle', { entity_id: this._switch });
    });
  }

  _show(state, info) {
    this._state = state;
    const $ = (s) => this.shadowRoot.querySelector(s);
    $('button').className = state;
    $('ha-icon').setAttribute('icon', { on: 'mdi:microphone', error: 'mdi:microphone-off' }[state] || 'mdi:microphone-outline');
    $('.title').textContent = { on: this._t('live'), busy: this._t('connecting') }[state] || this._c.name || this._t('name');
    $('.info').textContent = info || { on: this._t('tapStop'), busy: this._t('tapCancel') }[state] || this._t('tapTalk');
  }

  /* Works like a speakerphone; both directions stay open.
   * - While the visitor talks, the microphone is turned down by 12 dB.
   * - The doorbell picks up its own speaker and sends your voice back. That echo arrives after a fixed
   *   delay. The card measures how late and how loud it is, and turns down only that part. Sound that is
   *   clearly louder than the expected echo must be the visitor, so the volume stays up.
   * Returns the processed microphone track. */
  _damper(s, ctx, media) {
    const out = ctx.createMediaStreamDestination();
    const micGain = ctx.createGain();
    ctx.createMediaStreamSource(media).connect(micGain).connect(out);
    const makeMeter = (source) => {
      const a = ctx.createAnalyser();
      a.fftSize = 2048;
      source.connect(a);
      const buf = new Float32Array(2048);
      return () => {
        a.getFloatTimeDomainData(buf);
        return Math.sqrt(buf.reduce((sum, x) => sum + x * x, 0) / buf.length);
      };
    };
    const readOwn = makeMeter(micGain);   // what really goes to the doorbell
    let readVisitor, visitorFloor = 0.005, ownFloor = 0.005, duckUntil = 0, ticks = 0, openUntil = 0, howlUntil = 0;
    const log = [];                      // last 12 s: [time, own level, doorbell level]
    s.attachVisitor = (stream) => {
      try { readVisitor = makeMeter(ctx.createMediaStreamSource(stream)); }
      catch (e) { console.warn('porchcall-card: damping', e); }
    };
    s.damperTimer = setInterval(() => {
      if (!readVisitor) return;
      const now = performance.now(), own = readOwn(), visitor = readVisitor();
      log.push([now, own, visitor]);
      while (log[0][0] < now - 12000) log.shift();
      if (++ticks % 16 === 0) this._findEcho(s, log, now);
      /* background noise in the room does not count as talking */
      ownFloor = own < ownFloor ? own * 0.2 + ownFloor * 0.8 : Math.min(ownFloor * 1.002 + 1e-6, 0.05);
      const threshold = Math.max(0.015, ownFloor * 2.5);
      const e = this._echo;
      let loudest = 0;
      if (e) {
        for (let i = log.length - 1; i >= 0 && log[i][0] >= now - e.delay - 350; i--) {
          if (log[i][0] <= now - e.delay + 150) loudest = Math.max(loudest, log[i][1]);
        }
      }
      if (loudest > threshold && visitor > loudest * e.level * 2.5) openUntil = now + 300;   // louder than the echo
      /* howling: both sides sound loud and steady for a second. Speech always has short gaps. */
      const last = log.slice(-33);
      const steady = (k) => { const x = last.map((l) => l[k]), low = Math.min(...x); return low > 0.04 && Math.max(...x) < low * 2; };
      if (last.length === 33 && steady(1) && steady(2)) howlUntil = now + 1500;
      const howl = now < howlUntil;
      const echo = howl || (loudest > threshold && now > openUntil);
      if (s.audio) this._volume(s, echo ? 0.15 : 1);
      if (s.stat) {
        s.stat.n++; s.stat.sum += visitor; s.stat.peak = Math.max(s.stat.peak, visitor); if (echo) s.stat.down++;
      }
      if (this._c?.show_level && ticks % 16 === 0 && this._state === 'on' && !s.notice) {
        const peak = Math.max(...log.slice(-16).map((x) => x[2]));
        this.shadowRoot.querySelector('.info').textContent = `${this._t('tapStop')} · ${Math.round(peak * 100)}%${echo ? ' ↓' : ''}`;
      }
      if (visitor > Math.max(0.01, visitorFloor * 3) && !echo) duckUntil = now + 400;
      /* street noise: follows quickly down, slowly up, with an upper limit */
      visitorFloor = visitor < visitorFloor ? visitor * 0.2 + visitorFloor * 0.8 : Math.min(visitorFloor * 1.002 + 1e-6, 0.025);
      const duck = howl || now < duckUntil;
      if (duck !== s.ducked) {
        s.ducked = duck;
        micGain.gain.setTargetAtTime(duck ? 0.25 : 1, ctx.currentTime, duck ? 0.01 : 0.08);
      }
    }, 30);
    return out.stream.getAudioTracks()[0];
  }

  /* Echo delay: at which shift does the sound of the doorbell look most like my own voice?
   * Only the rhythm within words counts. The slow alternation of a normal conversation does not, otherwise
   * the answer of the visitor looks like an echo of my question. An echo must also be found at the same
   * delay for 2 seconds, and is forgotten when it is not found again for 12 seconds. */
  _findEcho(s, log, now) {
    const step = 40, n = 200, own = [], visitor = [];
    for (let k = 0, i = 0; k < n; k++) {
      const t = now - (n - 1 - k) * step;
      while (i < log.length - 1 && log[i][0] < t) i++;
      own.push(log[0][0] <= t ? Math.sqrt(log[i][1]) : 0);
      visitor.push(log[0][0] <= t ? Math.sqrt(log[i][2]) : 0);
    }
    const talking = own.map((x) => x * x > 0.03);
    if (talking.filter(Boolean).length < 25) return;   // not enough speech yet
    const rhythm = (x) => x.map((v, k) => {
      const part = x.slice(Math.max(0, k - 7), k + 8);
      return v - part.reduce((a, b) => a + b, 0) / part.length;
    });
    const a = rhythm(own), b = rhythm(visitor), match = [];
    for (let d = 3; d <= 40; d++) {   // up to 1.6 s
      let ab = 0, aa = 0, bb = 0, count = 0;
      for (let k = 0; k < n - d; k++) {
        if (talking[k]) { count++; ab += a[k] * b[k + d]; aa += a[k] * a[k]; bb += b[k + d] * b[k + d]; }
      }
      match.push(count < 25 ? 0 : ab / Math.sqrt(aa * bb || 1));
    }
    const best = Math.max(...match), at = match.indexOf(best), d = at + 3;
    const second = Math.max(...match.filter((_, k) => Math.abs(k - at) > 4));
    if (best < 0.6 || best - second < 0.2) {
      if (this._echo && now - s.echoSeen > 12000) this._echo = null;
      return;
    }
    if (!s.candidate || Math.abs(s.candidate.d - d) > 2 || now - s.candidate.last > 3000) s.candidate = { d, first: now };
    s.candidate.last = now;
    if (now - s.candidate.first < 2000) return;
    /* how loud does my voice come back? The median ratio over the moments I was talking */
    const v = [];
    for (let k = 0; k < n - d; k++) if (talking[k]) v.push((visitor[k + d] / own[k]) ** 2);
    if (v.length < 10) return;
    v.sort((x, y) => x - y);
    this._echo = { delay: d * step, level: Math.min(v[v.length >> 1], 1.5) };
    s.echoSeen = now;
    s.echo = d * step;
  }

  /* iPhones ignore the volume set by a web page, so there the sound is muted during the echo. */
  _volume(s, target) {
    const a = s.audio;
    if (s.speaker) { s.speaker.gain.setTargetAtTime(target, s.ctx.currentTime, 0.02); return; }
    if (s.canSetVolume === undefined) { a.volume = 0.5; s.canSetVolume = a.volume === 0.5; a.volume = 1; s.volumeNow = 1; }
    if (!s.canSetVolume) { if (a.muted !== target < 1) a.muted = target < 1; return; }
    if (s.volumeNow === target) return;
    s.volumeNow = Math.abs(target - s.volumeNow) < 0.05 ? target : s.volumeNow + (target - s.volumeNow) * 0.6;
    a.volume = s.volumeNow;
  }

  async _start() {
    clearTimeout(this._resetTimer);
    if (!navigator.mediaDevices?.getUserMedia) {
      this._fail(this._t('noMic'));
      return;
    }
    const s = (this._session = { pending: [], begin: performance.now(), stat: { n: 0, sum: 0, peak: 0, down: 0 } });
    this._echo = null;   // every call has its own delay
    /* Phones only allow sound to start within a few seconds after a tap, and the camera can be slower
     * than that. Starting the still empty player now, in the tap itself, keeps the permission. */
    s.audio = new Audio();
    s.audio.autoplay = true;
    s.audio.play().catch(() => {});
    /* the assistant has to be quiet right away */
    this._hass?.callWS({ type: 'porchcall/call', stream: this._c.stream })?.catch?.(() => {});
    const active = () => this._session === s;
    this._show('busy');
    const Ctx = window.AudioContext || window.webkitAudioContext;
    if (this._c.damping && Ctx) { try { s.ctx = new Ctx(); } catch (e) { /* then without damping */ } }
    try {
      const media = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
      });
      if (!active()) { media.getTracks().forEach((t) => t.stop()); return; }
      s.media = media;
      const mic = media.getAudioTracks()[0];
      let track = mic;
      if (s.ctx) {
        try {
          await Promise.race([s.ctx.resume(), new Promise((ok) => setTimeout(ok, 500))]);
          if (!active()) return;
          if (s.ctx.state === 'running') track = this._damper(s, s.ctx, media);
        } catch (e) { console.warn('porchcall-card: damping', e); }
      }
      s.timeout = setTimeout(() => active() && this._fail(this._t('unreachable')), 20000);
      const iceServers = await this._servers();
      if (!active()) return;
      if (this._c.camera) this._listen(s, iceServers);
      const sig = await this._hass.callWS({ type: 'auth/sign_path', path: `/api/webrtc/ws?url=${encodeURIComponent(this._c.stream)}` });
      if (!active()) return;

      const pc = (s.pc = new RTCPeerConnection({ iceServers }));
      const sender = pc.addTransceiver(track, { direction: 'sendonly' }).sender;
      /* if the phone suspends the audio context, send the plain microphone instead */
      if (track !== mic) {
        s.ctx.onstatechange = () => active()
          && sender.replaceTrack(s.ctx.state === 'running' ? track : mic).catch(() => {});
      }
      const url = this._hass.hassUrl(sig.path).replace(/^http/, 'ws');
      const ws = (s.ws = new WebSocket(url));
      const send = (type, value) => ws.readyState === 1 && ws.send(JSON.stringify({ type, value }));

      pc.onicecandidate = (e) => e.candidate && send('webrtc/candidate', e.candidate.candidate);
      pc.onconnectionstatechange = () => {
        if (!active()) return;
        clearTimeout(s.dropTimer);
        if (pc.connectionState === 'connected') {
          if (this._state === 'on') return;
          clearTimeout(s.timeout);
          s.timeout = setTimeout(() => active() && this._stop(), this._max * 1000);
          this._show('on', s.notice || '');
          if (this._c.timer) this._hass.callService('timer', 'start', { entity_id: this._c.timer }).catch(() => {});
        } else if (pc.connectionState === 'disconnected') {
          s.dropTimer = setTimeout(() => active() && this._fail(this._t('lost')), 3000);
        } else if (pc.connectionState === 'failed') this._fail(this._t('lost'));
      };
      ws.onopen = async () => {
        try {
          await pc.setLocalDescription(await pc.createOffer());
          send('webrtc/offer', pc.localDescription.sdp);
        } catch (e) { if (active()) this._fail(this._t('lost')); }
      };
      ws.onmessage = async (e) => {
        if (!active() || typeof e.data !== 'string') return;
        try {
          const m = JSON.parse(e.data);
          if (m.type === 'webrtc/answer') {
            await pc.setRemoteDescription({ type: 'answer', sdp: m.value });
            for (const c of s.pending.splice(0)) await pc.addIceCandidate(c);
          } else if (m.type === 'webrtc/candidate' && m.value) {
            const c = { candidate: m.value, sdpMid: '0' };
            if (pc.remoteDescription) await pc.addIceCandidate(c); else s.pending.push(c);
          } else if (m.type === 'error') {
            console.warn('porchcall-card', m.value);
            this._fail(this._t('unreachable'));
          }
        } catch (err) { console.warn('porchcall-card', err); }
      };
      ws.onclose = () => { if (active()) this._fail(this._t('lost')); };
    } catch (e) {
      console.warn('porchcall-card', e);
      if (active()) this._fail(e?.name === 'NotAllowedError' ? this._t('allowMic') : this._t('micFailed'));
    }
  }

  /* Short text of a problem, without addresses or passwords. */
  _brief(reason) {
    return String(reason?.message || reason).replace(/\w+:\/\/\S+|\d+(\.\d+){3}(:\d+)?/g, '…').slice(0, 60);
  }

  /* The phone refuses to play. Reconnecting does not help then, but the audio context that was started
   * in the tap may still make sound. The player has to keep running for that, muted. */
  _playAnyway(s, problem, tell) {
    console.warn('porchcall-card: playing', problem);
    s.reason = this._brief(problem);
    if (s.ctx?.state !== 'running') { s.refused = true; tell(`${this._t('deaf')} (${s.reason})`); return; }
    s.speaker?.disconnect();
    s.speaker = s.ctx.createGain();
    s.ctx.createMediaStreamSource(s.audio.srcObject).connect(s.speaker).connect(s.ctx.destination);
    s.audio.muted = true;
    s.audio.play().catch(() => {});
  }

  /* Sound of the visitor, through the camera entity Home Assistant already has (so no extra password).
   * If it drops, the card reconnects by itself; talking continues in the meantime. */
  async _listen(s, iceServers) {
    const pc = (s.pc2 = new RTCPeerConnection({ iceServers }));
    const active = () => this._session === s && s.pc2 === pc;
    let unsubscribe, pending, watchdog;
    const cleanup = () => { clearTimeout(pending); clearInterval(watchdog); pc.close(); unsubscribe?.(); unsubscribe = null; };
    s.stopListening = cleanup;
    const tell = (text) => { s.notice = text; if (this._state === 'on') this._show('on', text); };
    const retry = (reason) => {
      console.warn('porchcall-card: listening', reason);
      if (!active()) return;
      s.pc2 = null;
      cleanup();
      s.attempts = (s.attempts || 0) + 1;
      const brief = this._brief(reason);
      s.reason = brief;
      if (s.attempts > 6) { tell(`${this._t('deaf')} (${brief})`); return; }
      tell(`${this._t('restoring')} (${brief})`);
      s.retryTimer = setTimeout(async () => {
        const servers = await this._servers();
        if (this._session === s) this._listen(s, servers);
      }, s.attempts === 1 ? 200 : 1500);
    };
    try {
      if (!s.audio) { s.audio = new Audio(); s.audio.autoplay = true; }
      const audio = s.audio;
      /* first the direct camera of the integration, which has much less delay; if it fails the other one */
      const direct = (s.attempts || 0) % 2 === 0 && this._directCamera();
      const entity_id = direct || this._c.camera;
      const outgoing = [], incoming = [];
      let id;
      const send = (candidate) => this._hass.callWS({ type: 'camera/webrtc/candidate', entity_id, session_id: id, candidate }).catch(() => {});
      /* one unusable candidate is not a failure: there are always more */
      const addCandidate = (c) => pc.addIceCandidate(c).catch((e) => console.warn('porchcall-card: candidate', e));
      pc.addTransceiver('audio', { direction: 'recvonly' });
      pc.ontrack = (e) => {
        s.refused = false;
        if (s.speaker) { s.speaker.disconnect(); s.speaker = null; audio.muted = false; }
        audio.srcObject = e.streams[0] || new MediaStream([e.track]);
        audio.play().catch((f) => active() && f?.name !== 'AbortError' && this._playAnyway(s, f, tell));
        s.attachVisitor?.(audio.srcObject);
      };
      pc.onicecandidate = (e) => { if (e.candidate) { const c = e.candidate.toJSON(); if (id) send(c); else outgoing.push(c); } };
      pc.onconnectionstatechange = () => {
        clearTimeout(pending);
        if (pc.connectionState === 'failed') retry('connection failed');
        else if (pc.connectionState === 'disconnected') pending = setTimeout(() => retry('connection lost'), 2500);
      };
      /* connected but no sound: reconnect after 4 s without data (12 s at the start) */
      let bytes = 0, lastData = performance.now() + 8000;
      watchdog = setInterval(async () => {
        let total = 0, wait = 0, played = 0;
        try {
          (await pc.getStats()).forEach((x) => {
            if (x.type !== 'inbound-rtp') return;
            total += x.bytesReceived || 0; wait += x.jitterBufferDelay || 0; played += x.jitterBufferEmittedCount || 0;
          });
        } catch (e) { return; }
        if (!active()) return;
        if (total > bytes) {
          s.received = (s.received || 0) + total - bytes;
          bytes = total; lastData = performance.now();
          s.firstSound = s.firstSound || lastData - s.begin;
          s.direct = !!direct; s.buffer = played ? wait / played * 1000 : 0;
          if (s.notice && !s.refused) { tell(''); }
          if (total > 40000) s.attempts = 0;
        } else if (performance.now() - lastData > 4000) retry(bytes ? 'no more sound' : 'no sound received');
      }, 1000);
      await pc.setLocalDescription(await pc.createOffer());
      const stop = await this._hass.connection.subscribeMessage(async (m) => {
        if (!active()) return;
        try {
          if (m.type === 'session') { id = m.session_id; outgoing.splice(0).forEach(send); }
          else if (m.type === 'answer') {
            await pc.setRemoteDescription({ type: 'answer', sdp: m.answer });
            for (const c of incoming.splice(0)) await addCandidate(c);
          } else if (m.type === 'candidate') {
            if (pc.remoteDescription) await addCandidate(m.candidate); else incoming.push(m.candidate);
          } else if (m.type === 'error') retry(m.message);
        } catch (e) { retry(e); }
      }, { type: 'camera/webrtc/offer', entity_id, offer: pc.localDescription.sdp });
      if (active()) unsubscribe = stop; else stop();
    } catch (e) { retry(e); }
  }

  _fail(text) {
    this._stop();
    this._show('error', text);
    this._resetTimer = setTimeout(() => !this._session && this._show('off'), 8000);
  }

  /* Numbers only, for the log of the integration: did the sound of the visitor arrive, and was it audible? */
  _report(s) {
    const { n, sum, peak, down } = s.stat, a = s.audio, agent = navigator.userAgent;
    const percent = (x) => Math.round(x * 1000) / 10;
    this._hass?.callWS({
      type: 'porchcall/report',
      phone: /iPhone|iPad/.test(agent) ? 'ios' : /Android/.test(agent) ? 'android' : 'other',
      seconds: Math.round((performance.now() - s.begin) / 1000),
      received_kb: Math.round((s.received || 0) / 1024),
      visitor_mean: percent(n ? sum / n : 0),
      visitor_peak: percent(peak),
      turned_down: percent(n ? down / n : 0),
      echo_ms: s.echo || 0,
      reconnects: s.attempts || 0,
      playing: !!a && !a.paused && !!a.srcObject,
      damping: !!s.damperTimer,
      first_sound_ms: Math.round(s.firstSound || 0),
      reason: s.reason || '',
      direct: !!s.direct,
      buffer_ms: Math.round(s.buffer || 0),
    }).catch(() => {});
  }

  _stop() {
    const s = this._session;
    if (!s) return;
    this._session = null;
    try { this._report(s); } catch (e) { /* hanging up always goes on */ }
    clearTimeout(s.timeout); clearTimeout(s.dropTimer); clearInterval(s.damperTimer);
    s.media?.getTracks().forEach((t) => t.stop());
    clearTimeout(s.retryTimer);
    s.pc?.close(); s.ws?.close(); s.stopListening?.();
    if (s.audio) { s.audio.pause(); s.audio.srcObject = null; }
    s.ctx?.close().catch(() => {});
    this._show('off');
  }
}
/* an older page of the app can still load the card in the old way too */
if (!customElements.get('porchcall-card')) {
  customElements.define('porchcall-card', PorchCallCard);
  window.customCards = window.customCards || [];
  window.customCards.push({ type: 'porchcall-card', name: 'PorchCall button', description: 'Talk with the visitor at your Aqara G410 doorbell' });
}
