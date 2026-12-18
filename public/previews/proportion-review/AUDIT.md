# Tradition Archives: UX un grafiskā dizaina pārskats

16.12.2026. Sagatavots kopā ar diviem neatkarīgiem UX un grafiskā dizaina aģentiem. Pārbaudīts lokālais izpildījums, nevis vecā Google Sites vietne.

## Secinājums

Jāsakārto mērogs, komponentu proporcijas un vertikālais ritms. Saglabājams apstiprinātais grafiskais virziens: silts gaišs pamats, tumša tipogrāfija, zilzaļš akcents, dzīvu cilvēku portreti, asimetriskas ziņas un viens tumšs noslēgums. Nav vajadzīgs vēl viens vizuālās identitātes maiņas cikls.

Dizaina labojumi ir tikai atsevišķajā `/previews/proportion-review/` priekšskatījumā. Sākumlapas dizains nav pārrakstīts. Lietotājas atsevišķi pieprasītais ārējo saišu jaunās cilnes noteikums ieviests pamatvietnē.

## Pirmā prioritāte: proporcijas

1. **Resources dominēja pār informāciju.** Pie 1280 px loga abas ilustrāciju zonas bija 554 × 554 px. Resursu sadaļas augstums sasniedza 1124 px, un īstās ieejas saites atradās tālu zem sadaļas virsraksta. Cēlonis: `editorial.css` beigu noteikums abiem vizuāļiem uzspieda pilnas kolonnas kvadrātu.
   - Priekšskatījumā grafam ir 200 px kvadrāts lielajā skatā un līdz 220 px vidējā platumā, blakus oriģinālajam tekstam.
   - Grāmatai nav lieka fona kvadrāta; pilns vāks redzams aptuveni 140 × 216 px.
   - Pie 1280 px Resources sadaļa sarukusi līdz aptuveni 459 px. Telefonā vispirms lasāms nosaukums, apraksts un saite; ilustrācija saglabā kompaktu izmēru.

2. **Grāmatas fragments bija apgriezts jau avotā.** Izmantotais 1080 × 986 px PNG nebija pilns vāks. `object-fit:contain` nevar atjaunot trūkstošo attēla daļu.
   - Atrasts pilns 663 × 1024 px vāks izdevuma oficiālajā lapā: https://www.folklorefellows.fi/ffc-315/ .
   - Priekšskatījumā tas izmantots gan Resources ieejā, gan Publications lapā. Vāks ir taisns, ar saglabātu malu attiecību un redzamu izdevēja joslu.

3. **Atkārtotie sadaļu nosaukumi konkurēja ar hero.** Pie 1280 px tie bija 84,5 px, lielākos ekrānos līdz aptuveni 100 px.
   - Priekšskatījumā atkārtotajiem nosaukumiem maksimums ir 64 px; telefonā 44 px. Apstiprinātais galvenais virsraksts saglabāts.
   - Pamata teksta izmērs nav palielināts. Co-Chairs un līdzīgie apakšvirsraksti paliek salasāmi.

4. **Board vizuālā masa un liekas atstarpes.** Pilna platuma portreti, lielas sadaļu atkāpes un h4 pārlūka noklusētās apakšējās malas summējās.
   - Priekšskatījumā vadītāju portreti ierobežoti līdz 290 px, pārējie līdz 240 px. Visu cilvēku attēlu griezumi paliek līdzvērtīgi.
   - Vārdu tipogrāfija ir 22–26 px robežās; izņemta neapzinātā h4 apakšējā atkāpe un samazināta atstarpe līdz izvēršanai.

5. **Contacts tukšumi bija migrācijas kļūda.** Avotā palikušas vairākas tukšas rindkopas ar `<br>`. Tās saņēma pilnu rindkopas augstumu un malu atstarpes.
   - Priekšskatījumā izņemts tikai tukšais formatējums, neviens teksta vārds nav izņemts.
   - Kontaktu noslēgums pie 1280 px sarucis no aptuveni 769 līdz 372 px.

## Otra prioritāte: lasāmība un pieejamība

- **About:** sākotnēji rindkopa vizuāli nogriezta pēc sešām rindām. Priekšskatījumā redzama pilna oriģinālā ievada rindkopa; pilnā informācija joprojām izvēršama. Šī sadaļa tādēļ var būt nedaudz garāka, bet teksts vairs nepārtrūkst pusvārdā.
- **Read more:** redzamais teksts saglabāts, bet priekšskatījumā katrai ziņas saitei pievienots individuāls pieejamais nosaukums ar ziņas virsrakstu.
- **Vadības elementi:** grafa pauzes un filtru etiķetes priekšskatījumā palielinātas līdz 14 px. Pauzes pogai saglabāts vismaz 44 px aktivizēšanas augstums.
- **Digital resources:** priekšskatījumā vairs nav lēciena no h1 uz h5. Izvērstā ieraksta satura virsraksti pārkārtoti, saglabājot tekstus.
- **Kustība:** grafa animācija apstājas ārpus skata un respektē samazinātas kustības izvēli. Priekšskatījumā arī sākotnējā ikonu un mezglu sagatavošana atlikta, līdz Resources tuvojas skatam.
- **Tēma un A+:** pārbaudīts 390 px platums ar lielāko A+ un tumšo režīmu; horizontāla pārplūde netika novērota. Pārbaudes beigās atjaunots pamata izmērs un gaišais režīms.

## Katalogu lapas un navigācija

- Priekšskatījumā Archives, Digital resources un Publications virsraksti samazināti, lai meklēšana un saturs atrastos augstāk.
- Digitālo resursu meklēšana `folke` kopā ar Sweden deva vienu rezultātu; filtru atiestatīšana atjaunoja visus 17 ierakstus.
- Archives direktorijā saglabātas izvēršamas rindas, īsās saites un kopīgie valsts filtri. Map režīmā saraksts paliek pieejams zem kartes; turpmāk jāvērtē, vai pārslēga vizuālais nosaukums pietiekami skaidri izsaka šo uzvedību.
- Kartes aprakstiem netiek pievienota vietas precizitātes atruna. Vienā punktā esošu arhīvu logi saglabājami līdzvērtīgi.
- Kartes datu ielāde piesaistīta skripta URL, lai tā droši darbotos arī atsevišķā priekšskatījuma ceļā.
- Visām ārējām HTTP/HTTPS saitēm pamatvietnē iestatīts `target="_blank"` un `rel="noopener noreferrer"`. Iekšējās saites un e-pasta darbības netiek pārvērstas jaunās pārlūka cilnēs. Kartes Leaflet un OpenStreetMap atribūcijām noteikums iestatīts arī tieši.

## Atsevišķi redakcionāli jautājumi, kas nav klusi laboti

- About pilnajā saturā atkārtojas identiska rindkopa, kas sākas ar “The working group also proposes…”.
- News arhīvā ir atkārtoti notikumu ieraksti un vairākas otrās DH darbnīcas versijas.
- Vēsturiskā ieraksta “16th SIEF Congress Unwriting” numerācija jāpārbauda pret oficiālo avotu.
- Datu kopā UK/Scotland un US/United States of America kategorijas jānormalizē atsevišķā datu redakcijā.
- Hero attēla avots un citu vēl nemigrēto attēlu statuss paliek dokumentēts vietnes README; īstas arhīvu fotogrāfijas varēs izvēlēties atsevišķi.

Šie jautājumi ir satura/datu redakcija un nav sajaukti ar dizaina labojumiem. Teksti visos piecos priekšskatījuma maršrutos salīdzināti ar pašreizējās vietnes main saturu: tie sakrīt pēc atstarpju normalizācijas.

## Pārbaudes un robežas

- Pārskatīta sākumlapa, News, Archives & map, Digital resources un Publications.
- Izpildītas vietējās HTML saišu/enkuru un JavaScript sintakses pārbaudes.
- Pārlūkā apskatītas resursu, Board, About un publikācijas kompozīcijas; pārbaudīta mobilā navigācija, A+, tēma un digitālo resursu filtri.
- Pamatvietnes dizainā šie jauninājumi vēl nav ieviesti. Nav veikta GitHub publicēšana.

Pēc priekšskatījuma apskates lietotāja lūdza noņemt grafa kustības pogu. Tā noņemta gan pamatvietnē, gan priekšskatījumos; sistēmas samazinātas kustības izvēle joprojām tiek ievērota.
