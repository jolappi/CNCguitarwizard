# CNCguitarwizard – Prototype001

Lyhyt, tämänhetkinen valmistusspeksi. Kaikki mitat ovat millimetrejä, ellei
toisin mainita.

## Kaula ja otelauta

| Kohta | Speksi |
| --- | --- |
| Skaala | 609,6 mm / 24" |
| Kätisyys | Vasenkätinen (runko peilattu; kaula on symmetrinen) |
| Nauhat | 24 |
| Satulaleveys | 42 mm |
| Leveys 24. nauhalla / kannassa | 56 mm |
| Profiili | Ohut, pyöristetty D / Wizard-henkinen |
| Kokonaispaksuus 1. nauhalla | 17 mm, sisältää otelaudan |
| Kokonaispaksuus 12. nauhalla | 19 mm, sisältää otelaudan |
| Otelauta | Erillinen, 6 mm paksu, 430 mm säde |
| Otelaudan reunanauha | Valinnainen (`fretboard_binding_width`, 0 = ei, enintään 3 mm): otelauta jyrsitään nauhan verran kapeammaksi kummaltakin pitkältä sivulta, ja nauha liimataan reunoihin, joten lauta ja nauha yhdessä ovat satulan ja viimeisen nauhan levyiset (kaula pysyy niissä). Nauhaurat jyrsitään laudan reunojen läpi, ja nauhojen kannat lyhennetään reunanauhan kohdalta. FreeCAD-mallissa nauhat ovat omana kappaleenaan (`FretboardBinding`) |
| Otelaudan pää | 4 mm 24. nauhan jälkeen; samassa tasossa kannan lopun kanssa |
| Satulahylly | Kiinteä 5 mm ennen otelautaa; ei saa muuttua (paitsi `nut_style` "slot": satula urassa otelaudan päässä, ks. alla) |
| Nauhaurat | 0,6 mm × 2,7 mm |
| Blind-nauhaurat | Valinnainen (`fret_slot_end_inset`, 0 = urat laudan reunojen läpi, enintään 4 mm): jokainen ura, myös nollanauhan, loppuu niin monta mm ennen laudan kumpaakin reunaa uran omaa linjaa pitkin, joten ura ei näy sivulta (tavallisesti 2–3 mm). Reunanauhan kanssa mitta lasketaan laudan omasta reunasta. `Fretboard_slots` aloittaa ja lopettaa uran laudan sisällä, terän reuna sisäänvedon kohdalla, ja ohjelman muistiinpanot neuvovat lyhentämään jokaisen nauhan kantaa yhtä paljon kummastakin päästä (kruunu jatkuu reunaan). FreeCAD-malli ja plan-piirrokset (SVG, DXF) näyttävät urat lyhyempinä; inlay-editorin nauhaviivat ovat yhä reunasta reunaan |
| Vinot nauhat | Valinnainen `fret_slant_angle` (oletus 0°, enintään 10°): nauhat, otelaudan satulapää ja loppupää kallistuvat keskilinjan ympäri, diskanttipää kohti tallaa positiivisella kulmalla. Nauhajako pysyy tarkkana keskilinjalla; talla ja mikit pysyvät ennallaan |
| Multiscale | Valinnainen `bass_scale_length`: `scale_length` on silloin diskanttimensuuri ja `bass_scale_length` bassomensuuri (pidempi, enintään 1,15-kertainen); `perpendicular_fret` (oletus 7, 0 = satula) on kohtisuorassa. Jokainen nauha on suora ja osuu jokaisella kielellä tarkalleen oikeaan kohtaan; keskilinja saa mensuurien keskiarvon. Talla voi olla mikä tahansa: se pysyy suorana keskilinjan mensuurin kohdalla ja tallapalat säädetään kunkin kielen mensuuriin (säätövaran on riitettävä puoleen mensuurierosta kumpaankin suuntaan). Poikkeus on Tune-o-matic, jonka säätövara on liian pieni: sen tolpat (kohta, jolla kielet lepäävät) käännetään aina nauhojen mukaan, stop tail pysyy paikallaan. Hardtailin läpivientireiät voi kääntää samoin (`body_bridge_follows_fan`). Yksikieliset tallat ovat kukin oman kielensä mensuurin kohdalla viuhkan tallalinjalla. Mikkien kääntö on valinta (`body_pickups_follow_fan`): auto kääntää ne paitsi Tune-o-maticin kanssa, yes aina, no ei koskaan |
| Lukkosatula | `locking_nut`: auto (oletus) ottaa Floyd Rose Original R2 -lukkosatulan (41,3 mm), kun tallana on Floyd Rose tai Lo-Pro Edge (7- ja 8-kielisellä Floydilla Floyd Rosen 7- tai 8-kielisen satulan), muuten tavallinen satula; none, r2, r3 (42,85 mm), r7 (47,6 mm, 6,30 mm korkea, 15,5 mm syvä, kaksi ruuvia 18,6 mm välein) tai r8 (53,8 × 15,7 mm, kolme ruuvia 13,3 mm välein) valitsevat suoraan; kukin vaatii vähintään yhtä leveän `nut_width`:n (web-lomake leventää satulan leveyden valittaessa). Satula ruuvataan päältä kahdella ruuvilla (R2/R3: 13,59 mm välein, 7,5 mm satulalinjan takana, 2,5 mm × 8 mm esiporaus käsin satulan läpi). Sen etureuna on satulalinjalla ja hylly jatkuu 16 mm taaksepäin, joten lavan pinta, siirtymä ja lavan puolen truss rod -tasku alkavat sen verran taempaa. Satulan yläpinta on 0,38 mm nauhojen yläpintaa ylempänä (`fret_height` 1,2 mm): R2:n hylly on 1,73 mm liimapinnan yläpuolella, joten otelauta jatkuu satulan alle ja jyrsitään siinä hyllyn korkeuteen; R3:n hylly jäisi alle 1 mm:n, joten se istuu kaulan omalla hyllyllä 0,48 mm shimmin päällä |
| Nollanauha | `nut_style` "zero_fret": satulalinjalle tulee nauha (mensuuri alkaa siitä), ja satula on vain kielten ohjain sen takana, urassa kuten "slot"-tyylissä ja viilattu hieman nollanauhan yläpinnan alle. Otelauta jatkuu satulalinjan ohi: väli, ura, reunus ja loivennus, yhteensä 12,8 mm. Nollanauhan uran ja satulan väliin jää `zero_fret_gap` täyskorkeaa puuta, jotta nauhan saa painettua paikoilleen: vähintään 3 mm (`MIN_ZERO_FRET_WOOD`), lukkosatulan kanssa 5 mm (`MIN_ZERO_FRET_WOOD_LOCKING`), myös vinolla satulalla kohtisuoraan mitattuna. Tyhjänä väli on tämä vähimmäismäärä; pienempi arvo antaa virheen. Nollanauhan ura jyrsitään `Fretboard_slots.nc`-ohjelmassa ensimmäisenä (`Zero fret slot`) ja leikataan FreeCAD-mallissa; plan-kuva ja lapaeditori piirtävät sen. Lukkosatulan (Floyd Rose, myös `locking_nut` "auto" Floyd-tallan kanssa) kanssa nollanauha säilyy: lukkosatula on 5 mm nollanauhan uran takana ja sen yläpinta 0,25 mm nauhojen yläpinnan alapuolella (muuten 0,38 mm yläpuolella), joten kielet lepäävät nollanauhalla ja satula vain lukitsee ne. Otelauta jatkuu täyskorkeana nollanauhan alla satulan etupintaan asti, ja satulan hylly jyrsitään siitä taaksepäin; ruuvit ovat puolen satulan syvyyden päässä sen etupinnasta. Satulan on yhä seisottava otelaudan päällä (hylly vähintään 1 mm); korkeampi satula (7- ja 8-kielisten 6 mm laudalla) antaa virheen ja neuvon: paksumpi lauta, korkeammat nauhat tai ei lukkosatulaa. Lapaeditorin omassa ruudussa on satulan tyyli (`nut_style`), ja editori piirtää satulan (hyllyllä, urassa otelaudan jatkeessa, nollanauhan takana tai lukkosatulana tummana) |
| Satula urassa (Fender/Telecaster) | `nut_style` "slot": otelauta jatkuu satulalinjan ohi, ja siihen jyrsitään `nut_thickness` (3,5 mm) levyinen ura `nut_slot_depth` (3 mm) harjan alapuolelle; satula liimataan uraan, etupinta satulalinjalla. Uran takana otelauta jatkuu täyskorkeana `nut_slot_lip` (3 mm) ja loivenee sitten liimapintaan `nut_slot_taper` (3 mm) matkalla, eli otelauta päättyy 9,5 mm satulalinjan taakse. Ura jyrsitään inlay-ohjelmassa 1 mm terällä, loivennus ääriviivaohjelmassa 0,5 mm portain tasaterällä (hiotaan tasaiseksi). Uran alle on jäätävä vähintään 1 mm otelautaa. Lukkosatula korvaa urassa olevan satulan (nollanauhan kanssa se tulee nollanauhan taakse, ks. Nollanauha). Lavan puolelta säädettävä kaularauta avataan silloin Fender-tyylisesti ilman kantta (ks. Spoke wheel) |
| Satulan viilausohjain | `nut_jig` (oletuksena pois) lisää ohjaimen satulan kieliurien viilaukseen, leikattuna levystä omana `Jig_nut_slots`-ohjelmanaan: kampa, jonka paksuus (`nut_jig_thickness`, 3 mm) on sen pituus kaulan suunnassa. Se seisoo otelaudalla etupinta satulan etupintaa vasten; alapinta seuraa otelaudan sädettä laudan reunojen välissä, ja kummassakin päässä 4 mm leveä jalka ulottuu 3 mm laudan reunan alle ja halaa sitä 0,05 mm:n välyksellä, joten ohjain asettuu kaulan keskelle (jalan ja alapinnan kulmasta poistettu 1,5 mm:n neliö, johon laudan reuna mahtuu). Yläreuna kulkee säteen mukaisena `nut_jig_height` (5 mm, noin satula-aihion korkeus) laudan yläpuolella. Ylhäältä tulee jokaisen kielen kohdalle satulalla pystysuora ura, kielen paksuinen (`nut_jig_gauges`, yksi per kieli tuumina 0,010 tai tuhannesosina 10, missä järjestyksessä tahansa, paksuin bassopuolelle; tyhjä = tavallinen sarja: kitara .010–.046, 7-kielinen .010–.059, 8-kielinen .010–.074, 740 mm:stä alkaen basso .045–.105, viisikielinen .045–.130, kuusikielinen .032–.130) + `nut_jig_slot_play` (0,05 mm), nauhojen korkeuteen asti (`fret_height`, vähintään 0,5 mm). Kielen satulaviila uran läpi aloittaa satulan uran oikeaan kohtaan; viilan kallistus lapaa kohti ja kääntö virittimen tappia kohti tehdään käsin. Vinolla tai viuhkasatulalla ohjain asettuu satulan etupinnan suuntaan (paikat ja reunat `hypot(1, vinous)`-kertaisina). Ei lukkosatulan (ei uria) eikä nollanauhan kanssa (nauha on ohjaimen paikalla); hylätään myös, jos uralle jää alle 1 mm ohjausta tai ura ulottuu 0,5 mm:n päähän laudan reunasta. Ohjelma: yksi terä `nut_jig_tool_diameter` (0,6 mm, nauhauraterän koko, sen kierrokset ja Z-askel), levy kaksipuolisella teipillä ilman pidikkeitä, nollapiste ohjaimen keskellä; ensin urat (terää kapeampi ura yhtenä vetona, leveämpi seinästä seinään enintään 0,8 × terä välein), sitten ääriviiva läpi. Ohjelman muistiinpanot luettelevat urien leveydet ja ne urat, joille terä on liian leveä (0,3 mm terä leikkaa .010-kielen uran omanlevyiseksi, noin 1,5 mm levyyn); vähintään 1,4 mm terä hylätään. FreeCAD-mallissa ohjain on oma kappaleensa (`NutSlotJig`) satulan edessä otelaudalla, kaulan kallistuksen mukana; STEP-tiedostoon sitä ei viedä |
| Telecaster-kaula | Lapaeditorin *Start from* → Telecaster neck (`NECK_TEMPLATES`): satula urassa, suora 0° lapa, 6 virittimen rivi (`6_inline`), Telecaster-lavan muoto piirrettynä (183 mm pitkä, ääriviiva Wikimedia Commonsin piirroksesta "Fender headstock telecaster.svg" (GreyCat, CC BY-SA) skaalattuna: kuten Stratissa kuusi tappia seuraa kieliä suorassa, vinosti kärkeä kohti kulkevassa rivissä 45 mm:stä 24 mm:n välein (E–E 120 mm); bassoreuna levenee satulasta ja kulkee suorana tappien vieressä 12 mm ulompana (pohja pitää reiät 11 mm:n päässä reunasta, `tuner_edge_offset`, ja 6 mm puuta sivulla, `tuner_edge_clearance`; muut kaulapohjat palauttavat 15 ja 8); diskanttireuna pullistuu, kapenee vyötäröksi ja levenee kärjen pyöreään nokkaan; muokattavissa) ja kaularaudan säätö kantapäässä (vintage); `truss_rod_adjustment` headstock antaa modernin säädön satulan takaa |
| Terävät 6-rivilavat | Lapaeditorin *Start from* → Jackson pointed neck ja ESP Alexi neck (`NECK_TEMPLATES` "jackson", "alexi"; mitattu suoraan edestä otetuista tuotekuvista nauhojen avulla skaalattuina, mockuppeja): Jackson RR1:n 13° terävä lapa – suora lukitusmutterin ohi, kovera levennys pyöristettyyn korvaan, suora viritinreuna 40° keskiviivan yli kulmaan ja siitä jyrkästi kärkeen 84 mm diskanttipuolelle, toinen reuna pitkä kovera kaari, kuusi tappia 23,6 mm välein suorassa rivissä 9,5 mm viritinreunan sisällä; LTD Alexi Hexedin 13° lapa – jyrkkenevä levennys teräväksi korvaksi, suora viritinreuna 29° kärkeen asti 34 mm diskanttipuolelle, toinen reuna lähes suora pehmeään polveen ja pää nousee kärkeen, tapit 22,8 mm välein 11,7 mm reunan sisällä. Jackson RR- ja Alexi Hexed -tyylit käyttävät niitä kuusikielisinä (pohja on piirretty kuudelle virittimelle) ja asettavat kaula-aihioksi laminoidun kaikilla kielimäärillä (`neck_blank` "laminated", `InstrumentStyle.machining`): lapa on syvempi kuin 44 mm runko, jonka läpi kaula kulkee, joten sen alle liimataan pala. Läpikulkeva kaula saa palan aina, kun lapa on runkoa syvempi (muuten yksi lankku ei riitä); pala on lavan tarpeen paksuinen, vähintään 10 mm (`NECK_THROUGH_BLOCK`) |
| Lapapohjat | Lapaeditorin *Start from* → Stratocaster neck, Gibson style neck, Flying V neck, Explorer neck, Mockingbird neck tai Music Man neck (`NECK_TEMPLATES`, mockuppeja tuotekuvista jäljitettyinä, kuusikieliselle): Stratocaster suora 0° lapa satula urassa, virittimet 22,5 mm välein 51 mm:stä ja virittimien puoleinen reuna suorana tappien linjassa; Gibson 17° 3+3 "open book" -yläreunalla; Flying V 17° 3+3 kapeneva lapa pyöristettyyn kärkeen; Explorer 17° 6 rivissä "hockey stick" -lapa, jonka kärki kääntyy diskanttipuolelle (kärki muotoiltu käsin täyteläisemmäksi) ja virittimet ovat alkuperäisen tapaan 18,7 mm välein suorana rivinä jyrkkää reunaa pitkin (`tuner_inline_offsets`: rivin tappien paikat keskiviivasta annettuina, kielet taittuvat satulalla tapeille; tyhjä = tapit kielten linjoilla); Mockingbird B.C. Richin 3+3 -lapa, jonka yläreuna nousee keskeltä kärkeen (kärki piirretty käsin korkeammaksi); 3+3-lapojen virittimien asemat alkuperäisen mukaan.; Music Man -lapa Axisin 0° 4+2 -lapa (bassopuoli suorana, pyöreä kärki diskanttipuolelle kallistuen ja kaari sen alla), tapit kuvan paikoilla (`tuner_hole_points`) 12–14 mm reunoista, kaularaudan säätöpyörä kannassa |
| Lavan loft | FreeCAD-malli lavasta on yksi pehmeä lofti poikkileikkausten läpi kärjestä satulaan; leikkaukset ovat enintään 3 mm:n päässä toisistaan (`MAX_HEADSTOCK_SECTION_GAP`), joten jyrkästi kääntyvä piirretty kärki mallinnetaan piirretyn mukaisena eikä lofti kierry kiemuralle. Muotoiltu kärki (Gibsonin, Les Paulin ja SG:n) loftataan 1 mm sen kaukaisimman kohdan ohi ja leikataan muotoonsa särmiöllä, joka ylittää loftin kyljet kohtisuoraan siitä, missä kärki on 0,3 mm kyljen sisäpuolella (`TIP_CUT_CLEARANCE`): kärki lähtee kulmistaan kylkeä pitkin, ja kylkeä hipova leikkaus epäonnistui FreeCADissa ja jätti loftin suoran pään. Kulmaan jää enintään 0,3 mm:n suikale. Missä lavan leveys muuttuu nopeasti (Stratin pyöreä pää), leikkauksia lisätään puolittamalla, kunnes leveys muuttuu kahden leikkauksen välillä enintään 1,5 mm (`MAX_HEADSTOCK_WIDTH_STEP`), kuitenkin enintään 0,2 mm:n välein (`MIN_SECTION_GAP`): kaksi leikkausta 2,5 mm:n päässä (6 ja 32 mm leveät) tekivät päähän tasaisen pinnan ja lipan. Stratocaster-kaulan reunat kiertävät pään ympäri 1,2 mm:n päähän toisistaan, eivät 6 mm:n suoraan kärkeen |
| Alkuperäiset runkopohjat | Stratocaster- ja Jackson RR -runkopohjat vastaavat alkuperäisiä (ESP LTD Alexi Hexed on RR:n ääriviivalla): aiemmin käsin muokatut sarvet, siivenkärjet, V-lovi ja kaulaliitos on palautettu. Strat on jäljitetty uudelleen viitepiirroksesta (127 ohjauspistettä, 0,25 mm:n sisällä, kaulapääty suora), RR viitekuvasta (98 pistettä, kaulaliitoksesta bassosiiven kärkeen 532 mm, V:n reunan jakki jätetty pois). Nimet: "traced from the original". Alexi Hexedin piirtämättömät portaat ovat 12 ja 35 mm reunasta (40 mm osuisi RR:n omalla ääriviivalla mikkiin) |
| Runkopohjan lataus | Runkoeditorin *Start from* -valinta lataa pohjan heti (*Load* lataa sen uudelleen, peruutus palauttaa valinnan). Edellisen pohjan muodon ulkopuoliset arvot (Alexi Hexedin yksi mikki, yksi volume, Floyd Rose ja porrastettu kansi) palaavat oletuksiin, jos ne ovat yhä sellaisina kuin pohja ne jätti; itse muutettu arvo säilyy |
| Kaulapohjan lataus | *Start from* -valinta lataa kaulapohjan heti (myös `headstock_style`; *Load* lataa sen uudelleen, peruutus palauttaa valinnan), ja pohjan asettamatta jättämät virittimien ja kärjen asetukset palaavat oletuksiin (`NECK_TEMPLATE_RESETS`), joten edellisen pohjan virittimien paikat tai kärki eivät jää voimaan |
| Lapaeditori ja vanha piirros | Piirretty lapa on sen reunat: sovitetun ääriviivan leveyksiä ei tarkisteta sille, joten pitkä `headstock_length` ei estä piirrettyä lavaa. Tallennettu piirretty lapa, johon virittimet eivät enää mahdu (mensuurin tai satulan muutos siirtää rivin tappeja reunaa kohti), tai jonka reunat ristevät, aukeaa lapaeditoriin: ongelma näkyy punaisella, kaiverrus piirretään lavalle kunnes reunat korjataan, ja *Start over* palauttaa aina sovitetun lavan |
| Virittimien reiät lapaeditorissa | Reikää voi raahata: se liukuu oman reunansa suuntaisesti pysyen yhtä kaukana reunasta kuin ennen, jotta virittimen koneisto ja nuppi jäävät reunan ulkopuolelle (Shift-raahaus siirtää sen vapaasti), ja pitkittäin oman puolensa naapurien välissä. Raahattu reuna vie oman puolensa reiät mukanaan, kukin yhtä kauas reunasta kuin ennen. Paikat tallentuvat kenttään `tuner_hole_points` (jokaiselle reiälle etäisyys satulasta ja siirtymä keskiviivasta oman puolen suuntaan, tyylin järjestyksessä), joka ohittaa tyylin asettelun: sovitettu ääriviiva sovitetaan siirrettyjen reikien ympärille, piirretty tarkistetaan niitä vasten, ja lapa pitenee, jos viimeinen reikä sitä vaatii. Editori kertoo myös, jos kahden reiän väliin jää alle `tuner_hole_clearance` puuta. Tyylin, kielten määrän tai tyylin viritinasetusten muutos käsin, *Start over* ja lapapohja palauttavat tyylin asettelun; ladattu suunnitelma ja Undo säilyttävät pisteet. Tyyliin sopimattomat pisteet (eri määrä, ei äärellinen, puoli ei etene satulasta kärkeen) hylätään kentän nimeten |
| Lavan virheet | Lapa, jota ei voi piirtää, nimeää korjattavan asetuksen: sovitettu ääriviiva kapenee kärjessä olemattomiin (3+3:n reunat suppenevat, joten `headstock_length` kauas virittimien ohi, oletuksella noin 370 mm: lyhennä sitä, tuo viimeinen viritin lähemmäs satulaa tai anna `headstock_tip_width`), tai satulan, juuren, olkapään tai kärjen leveys ei ole positiivinen. Lapaeditori kertoo myös, jos `tuner_inline_offsets` ei sovi tyylin riviin tai lukkosatula on kaulaa leveämpi |
| Satulahylly vinolla satulalla | Pitenee satulapään vinouden verran, jotta satulalle jää 5 mm siltäkin puolelta, jolla satulapää on taaimpana; hylly on tasainen koko pituudeltaan |
| Kampattu otelauta | `fretboard_scalloped`: jokainen nauhaväli nauhasta `fretboard_scallop_from_fret` (oletus 15; 0 = satulasta) viimeiseen nauhaan kovertuu keskeltä `fretboard_scallop_depth` (2 mm) syväksi ympyränkaarena nauhojen suunnassa; kummallekin puolelle nauhaa jää `fretboard_scallop_land` (1,5 mm) tasaista nauhan jalalle, ja kaari loivenee tasaiselle osalle syvennyksen päiden 15 %:lla (`SCALLOP_EASE`), joten reunaan ei jää harjaa. Syvennys on yhtä syvä koko otelaudan leveydeltä eli seuraa radiusta, ja vinoilla tai viuhkanauhoilla se kallistuu nauhojen mukana (`FretboardScallops`). FreeCAD-malli lofttaa otelaudan ja reunanauhan kovertunutta pintaa pitkin (16 riviväliä kutakin syvennystä kohden); nauharaot seuraavat edelleen nauhojen omia rivejä. `Fretboard_scallops.nc` jyrsii syvennykset pallopäällä inlayden liimauksen ja tasoituksen sekä nauharakojen jälkeen (se leikkaa inlayt), rasterina kaulan suuntaan 0,5 mm:n välein; liian jyrkkä syvennys pallolle jää matalammaksi, ja ohjelman huomautus kertoo sen. Koska syvennykset jyrsitään inlayden läpi, kaikki inlay-taskut syvennetään automaattisesti 1 mm syvemmiksi kuin syvin merkin päällä oleva syvennys (`SCALLOP_INLAY_KEEP`; 2 mm:n syvennyksillä 3 mm), jos `inlay_depth` ei jo ole, jolloin palat tulevat edelleen yhdestä levystä, ja otelaudan reunaan syvennyksen alle on jäätävä vähintään 1,5 mm (`SCALLOP_FLOOR`); aloitusnauha 0…viimeinen−1, ja tasaisten osien välin on oltava yli kaksi kertaa syvennyksen syvyys |
| Inlayt vinoilla nauhoilla | Seuraavat nauhoja: blockit kallistuvat nauhojen mukana, piikkilanka kääntyy nauhojen kulmaan, pisteet siirtyvät nauhojen väliselle linjalle |
| Inlayt | 2 mm syvät välissä 3, 5, 7, 9, 15, 17, 19, 21 (12 ja 24 kaksois-), valinnalla `inlay_first_fret` (oletuksena pois) myös 1. nauhalla, jolloin muiden nauhojen valitut merkit pysyvät paikoillaan; tyyli `inlay_style`: piikkilanka (oletus) tai pyöreä dotti (Ø 6), joista 12. ja 24. nauhalla kaksi; piikkilanka 2 (`barbed_wire_2`): rakentajan piirroksesta (`barbedwiretrue.dxf`) jäljitetty piikkilangan solmu yhtenä palana, kaksi kierrettyä lankaa, kolme kierrettä ja neljä piikkiä, laudan poikki 80 % sen leveydestä, yksi jokaisella merkkinauhalla (myös 12. ja 24.), lyhyissä nauhaväleissä pienempänä 1,5 mm nauhoista; tai yksi otelaudan yli ulottuva kuvio nauhavälissä (60 % nauhavälistä, 5 mm reunasta, kapenee otelaudan mukana): Gibson-blokki, Les Paul -trapetsi (pitkä bassopuolella, diskanttipuoli 55 %), Jackson-sharktooth (kolmio, kärki diskanttipuolella), suunnikas, vinoneliö tai Gibson split block (blokki halkaistu lävistäjää pitkin kahdeksi palaksi 1,5 mm välein); tai oma piirretty kuvio (`custom`, ks. Piirretty inlay); tai symboli jokaisella merkkinauhalla (myös 12. ja 24.) niin suurena kuin nauhaväliin mahtuu (enintään 60 % otelaudan leveydestä, 1 mm nauhoista, ohuin kohta vähintään 1,1 mm 1 mm:n inlay-terälle): riimut (`runes`, vanhemman futharkin riimu kullekin nauhalle, valittavissa inlay-editorissa merkityksineen tai arpomalla (*Random runes*, ei kahta samaa), `inlay_runes`; oletussarja fehu, uruz, thurisaz, ansuz, algiz, sowilo, tiwaz, ehwaz, mannaz, othala eli vauraus, voima, suojelus, viisaus, suojelus, aurinko, voitto, hevonen, ihmiskunta ja perintö), latinalainen risti (`cross`, pystyssä soittoasennossa kuten riimut: pitkä haara otelaudan poikki, pää bassoreunaa kohti; vanhalla nimellä `iommi_cross` tallennettu design latautuu `cross`-tyylinä), rautaristi (`iron_cross`), ankh (`ankh`, jäljitetty valuankhin valokuvasta: pisaramainen silmukka pisaramaisen reiän ympärillä, levenevät pyöreäpäiset käsivarret ja jalkaa kohti levenevä varsi; symmetriseksi tehtynä ja 0,011 pituudestaan joka puolelta vahvistettuna, jotta varsi ja käsivarret ovat 0,1 leveät; pystyssä kuten risti, silmukka bassoreunaa kohti; yksi pala, jonka silmukan sisään jää puu (`InlayMarker.holes`): tasku jyrsitään puusaaren ympäri ja palasta jyrsitään reikä ensin, 0,1 mm väljempänä; viimeisillä nauhoilla, joilla silmukka jäisi alle 1,1 mm:n, reikää pienennetään keskipisteensä ympäri 2,5 %:n askelin, 24" skaalan 24. nauhalla noin 78 %:iin), luodinreikä (`bullet_hole`: puusta jätetty reikä keskellä, säröillyt rengas ja yhdeksän säröä, kolme suoraa ja neljä salaman tavoin mutkittelevaa, joista kaksi haarautuu; joka nauhalla eri asentoon käännettynä), yin ja yang (`yin_yang`: vaalea puolisko ja vaalea piste upotettuina, otelaudan puu tumma puolisko; renkaan kanssa, missä tilaa on, 24" skaalalla 21. ja 24. nauhalla ilman), X (`x_mark`, aarrekartan risti), viikate (`scythe`, jäljitetty käyttäjän omasta piirroksesta terää hieman leventäen: taitettu varsi ja terä, terä bassoreunaa kohti, enintään 86 % otelaudan leveydestä, yksi joka merkkinauhalla; `scythe_pair`: sama, mutta 12. ja 24. nauhalla kaksi vierekkäin, toinen puoli kierrosta käännettynä), nyrkki (`fist`, heavy-nyrkki piikkirannekkeessa: pystyyn nostettu oikea käsi, rystyset bassoreunaa kohti, peukalo ylhäällä etu- ja keskisormen yli, enintään 82 % otelaudan leveydestä; yksi pala, jossa sormien ja peukalon välit ovat otelaudan puuta; rannekkeessa kaksi pitkää piikkiä kummallakin puolella; viimeisillä nauhoilla kolmisormisena), pelikorttien maat (`card_suits`: pata, hertta, ruutu ja risti vuorotellen; `card_spade`, `card_heart`, `card_diamond` ja `card_club`: sama maa joka merkkinauhalla; pystyssä kärki tai pää bassoreunaa kohti, kukin yhtenä palana, padan ja ristin varsi vähintään 1,1 mm; 1. nauhan merkin kanssa 1. nauhalla on risti ja muiden nauhojen maat pysyvät samoina), viikinkisymbolit (`viking`, symboli kullekin nauhalle valittavissa inlay-editorissa kuten riimut tai arpomalla, `inlay_vikings`; oletuksena kaikki kahdeksan järjestyksessä): salama (`lightning`), Mjölnir (`mjolnir`, Thorin vasara rakentajan luonnoksen mukaan, pää bassoreunaa kohti: pää kohoaa keskeltä pyöreäksi kruunuksi, sen alapinta kaartuu ylös varteen ja varren päässä on nuppi), valknut (`valknut`, Odinin solmu: kolme toisiinsa punottua kolmiota), Yggdrasil (`yggdrasil`, maailmanpuu), Jörmungandr (`jormungandr`, maailmankäärme renkaana häntäänsä purren), viikinkilaiva (`viking_ship`), parrakirves (`viking_axe`) ja Odinin kolme sarvea (`horn_triskelion`); yhdellä viikinkisymbolilla tyylinä tallennettu design latautuu `viking`-tyylinä, sama symboli joka nauhalla; tai sekalaiset merkit (`mixed`, `inlay_mixed`): mikä tahansa merkki kullekin nauhalle valittuna inlay-editorissa tai arpomalla, minkä tahansa muun tyylin merkki, viikinkisymboli tai riimu, kukin tehtynä niin kuin sen oma tyyli sen kyseiselle nauhalle tekee (oletuksena dotti joka nauhalla). Jokaisen nauhan merkin voi viedä SVG- tai DXF-pohjaksi ja tuoda piirroksen takaisin sen nauhan omaksi merkiksi (`inlay_imported`, `imported_1`…): kaikki suljetut muodot luetaan, muodon sisällä oleva on puuta ja sen sisällä taas pala. Tuotu merkki pysyy piirretyn kokoisena nauhavälin keskellä ja pienennetään tasaisesti (ei venytetä) vain, jos se ei mahdu 1 mm:n päähän nauhoista ja reunoista; jos se on jollain nauhalla liian ohut inlay-terälle, sitä vahvistetaan siellä tasaisesti joka puolelta 0,05 mm:n askelin, kunnes terä mahtuu kaikkialle terävien kärkien viimeistä 2 mm:ä lukuun ottamatta; vasenkätisessä se käännetään puoli kierrosta, ei peilata. Random pitää jokaisen tuodun merkin laudalla satunnaisella nauhalla ja arpoo muut. Pyöreät symbolit, viikate, nyrkki, pelikorttien maat ja viikinkisymbolit piirretään kokonsa mukaan: mikään osa ei jää alle 1,1 mm:n, joten viimeisten nauhojen merkit ovat pelkistetympiä (24" skaalalla valknut ja sarvet punottuina kuudesta palasta vain suurimmissa nauhaväleissä, muualla yhtenä palana; puusaarekkeet vain, missä ne ja niiden ympärys ovat 1,1 mm leveät). Riimut piirretään pyöreällä kynällä vedettyinä viivoina (12 % korkeudesta), niiden sulkemat alueet täytettyinä (inlay-pala ei voi sisältää puusaarta; Jera on kaksi palaa), pystyssä bassopuoli ylöspäin edestä katsottuna soitettaessa, joten editorissa ne näkyvät ylösalaisin |
| Piirretty inlay | `inlay_style` "custom": kuvio piirretään kerran ensimmäisen merkin nauhaväliin web-sovelluksen inlay-editorissa (*Inlay design*, lapaeditorin alla), kulmat `inlay_points`-listana `[pitkittäin, poikittain]`: pitkittäin 0 satulan puoleinen nauha ja 1 merkin oma nauha, poikittain osuus otelaudan puolikkaasta leveydestä bassoreunaa kohti (−1…1). Kulmat yhdistetään suorilla ja pyöristetään 1 mm (pyöreäksi merkityn kulman kautta kuvio kaartuu, ks. Terävät kulmat ja suorat välit piirroksissa). Jokainen merkki on sama kuvio sovitettuna omaan nauhaväliinsä ja otelaudan leveyteen siinä, eli merkit lyhenevät runkoa kohti ja levenevät otelaudan mukana. Vähintään 3 kulmaa, sivut eivät saa leikata toisiaan, ja jokaisen merkin jokaisen kulman on jäätävä 1 mm (`CUSTOM_CLEARANCE`) nauhaurista ja reunoista; muuten virhe kertoo nauhan. Editori näyttää katkoviivalla alueen, jossa kuvio mahtuu jokaiseen merkkiin (`custom_limits`: lyhin nauhaväli ja kapein kohta), ja raahaus pysähtyy siihen. Editori aloittaa valitun tyylin merkistä (`editable_points`), ensimmäinen muokkaus vaihtaa tyyliksi custom; *Start over* palauttaa blokin. Tyhjä `inlay_points` = blokki |

## Kanta ja kiinnitys

| Kohta | Speksi |
| --- | --- |
| Kannan puupaksuus | 20 mm otelaudan alla |
| Tasainen kiinnitysalue | Säädettävä, vähintään 40 mm; Prototype001: 54 mm |
| Kannan alapuoli | Tasainen runkoon kiinnittämistä varten |
| Kannan sivut | Suorakulmaiset: kiinnitysalueen poikkileikkaus on suorakaide (sivut pystysuoraan liimapinnasta täyteen syvyyteen, pohja tasainen reunoihin asti), joten kanta sopii kaulataskun suoriin seiniin ilman pyöristettyjä reunoja |
| Liitos | Kapeneva, pyöristetty D-profiilista kannan suoralle alueelle |
| Heel root | Säädettävä; oletus 45 mm |
| Keskiscoop | Säädettävä; oletus 1,5 mm sisäänpäin |

Tasainen kiinnitysalue säilyy kokonaan tasaisena. Pyöristetty siirtymä tehdään
ennen sitä, myös sivusuunnassa.

## Satulan pään U-liitos

Kaulan pään U-muoto tehdään pystyakselisella sylinterillä. U-sylinterin ja
D-profiilin liittymä on yhtenäinen, pyöreä juuripinta: D-profiilin muotojen
tulee lähteä sylinteristä sekä kaulan suuntaan että sivuille. Pyöristys tehdään
vain U-sylinterin kahdelle pystysivulle, niissä kohdissa joissa sylinterin
sivuseinä liittyy jo olemassa olevaan kylkipyöristykseen; keskimmäinen kaari
ja uloimmat päät jätetään ennalleen. Se ei ole erillinen ura. Satulahylly
pysyy aina kiinteänä 5 mm:nä. Tällä 5 mm alueella keskikohta pysyy tasaisena,
mutta reunojen D-profiili jatkuu pituussuunnassa kaulan päähän asti ennen
liittymistä U-sylinteriin.

## Soitin

Lomakkeen ensimmäinen valinta on soitin: sähkökitara (oletus), 7-kielinen,
8-kielinen, bassokitara, 5-kielinen basso, headless-kitara tai
headless-basso (`Prototype001Parameters.for_instrument`). Headless-soittimissa
(`headless`) ei ole lapaa eikä virittimiä: kaula päättyy 35 mm satulan taakse
(`headless_length`, 25–80 mm) tasaiseen, satulan levyiseen päähän
liimapinnan tasossa, johon kielten kiinnitin ruuvataan, ja kielet viritetään
headless-tallasta (`HeadlessBridgeSpec`, `kind` "headless"): tallan ja
virittimien yhteinen levy ruuvataan kannen päälle neljällä ruuvilla
levyn kulmiin (pilottireiät 3 × 12 mm), levy 12 mm satulalinjan edessä,
90 mm pitkä ja 10 mm uloimpien kielten ulkopuolelle (kitara 6 × 10,5 mm,
basso 4 × 19 mm kielijako). Levy on tallan ala, jonka pleksi ja kaiverrus
väistävät, ja sen on mahduttava rungolle. Headless-kitarassa
tallamikki on 38 mm tallalinjan edessä, jotta se jää 6 mm irti levystä. Muut
arvot ovat kitaran ja basson. 5-kielinen basso on 4-kielisen
oletukset 47 mm satulalla (kielijako 9,5 mm), 18 mm kielijaolla tallassa,
77 mm kannalla, 4+1-lavalla (Jazz V -tyyli; myös 3+2, 2+3, 1+4 ja 5 rivissä)
ja viisikielisellä tallalla; sen Jazz-mikin kolo on Warmothin 5-kielinen
4-1/8" (104 mm).

7-kielisen oletukset: 25,5" (647,7 mm) skaala, satula 48 mm, kanta 66 mm,
otelaudan säde 400 mm, 7 viritintä rivissä (tai 4+3 / 3+4) ja seitsemän
kielen läpimenevä hardtail. 8-kielisen: 27" (685,8 mm) skaala, satula 55 mm,
kanta 76 mm, 8 viritintä rivissä (tai 4+4) ja kahdeksan kielen hardtail.
Kitaran humbuckerit ja singlet pitenevät 12 mm jokaista kuudennen yli
menevää kieltä kohden, ja runko levenee keskilinjasta saman verran
(`body_widening`, tyhjänä 12 mm / lisäkieli), jotta leveämpi kanta ja mikit
mahtuvat. Kahler 7300 ja Floyd Rose saa 6-, 7- ja 8-kielisinä
(`string_count` tallan omissa tiedoissa, pidetään soittimen kielimäärässä;
web-lomake pitää sen samana). Floydin leveydet seuraavat tappien väliä
samoin marginaalein kuin Floyd Rosen 6- ja 7-kielisissä
jyrsintäpiirustuksissa (seinät 8,89 / 12,45 mm tappien ulkopuolella,
lohkon kolo 8,94 mm tappiväliä leveämpi, hienosäätimien osa 2,79 mm
kapeampi): 7-kielinen tappiväli 84,58 mm, upotus 105,92 mm, lohkon kolo
93,52 mm ja hienosäätimet 81,79 mm; piirustuksen mukaan ei syvempää
lohkotaskua jousikolon pohjan alle (ohjeet kertovat, miten jousikolon
takapäätä syvennetään käsin, jos lohko koskee syvässä sukelluksessa).
8-kielisestä Floyd Rose ei julkaise jyrsintäpiirustusta: se on 7-kielinen
levennettynä FRT8:n 95,5 mm tappiväliin. Pituudet ja syvyydet ovat samat
kuin 6-kielisessä. Tyhjäksi jätetyt leveydet tulevat kielimäärästä
(`FloydRoseSpec.widths()`). Kahler 7327/7328:n (7 ja 8 kieltä) kolo on
20,32 mm leveämpi, 85,36 mm, kuten Kahlerin asennusohjeissa (3,400" vs.
2,600"). Tune-o-matic on mitoitettu kuudelle kielelle, eikä sitä voi
valita 7- ja 8-kielisille.

Yksikieliset tallat (`SingleStringBridgeSpec`, `kind` "single_string"):
jokaisella kielellä on oma pieni talla (oletuksena ABM 3710 -tyylinen
bassotalla 60 × 15 mm, 19 mm kielijako). Kukin ulottuu 15 mm kielensä
mensuuripisteen eteen, ja siinä on kaksi 3 × 12 mm ruuvin esiporausta
keskilinjalla 6 mm päistä sekä halutessa 4 mm kielen läpivienti 30 mm
mensuuripisteen takana. Multiscalessa jokainen talla on oman kielensä
mensuurin kohdalla viuhkan tallalinjalla, silti suorassa kieleensä nähden,
joten talla seuraa viuhkaa kääntymättä. Tallojen yhteinen ala on
tallan levy, jota pleksi väistää. Talla ei saa olla kielijakoa leveämpi.
Hardtailin voi asentaa myös top-load-tyyliin (`string_through` pois): kielet
kulkevat tallan takaosan läpi eikä runkoon porata läpivientejä
(useimmat bassotallat käyvät kumminkin päin). Jokaisen rungon läpi menevän
kielireiän (myös yksikielisten tallojen) alle porataan takaa holkin upotus
`body_string_ferrule_diameter` × `body_string_ferrule_depth` (kitara 8 × 6 mm
eli 5/16", basso 9,5 × 6,5 mm eli 3/8"; syvyys 0 = käsin) `Body_back`-ohjelmassa,
ja holkki peittää sen. Tallojen asennusmuistiinpanot (reitityspiirros, mitä
tarkistaa, mitä tehdään käsin) näkyvät `Body_top`-ohjelman
muistiinpanoissa. Sivuttain käsin porattavat reiät (CNC ei poraa
vaakasuoraan) mallinnetaan: Floydin trem-clawn kaksi ruuvia, 3,5 mm
pilotit 4,2 mm ruuveille (`claw_screw_diameter`) 30 mm syvälle
(`claw_screw_depth`) jousikolon kaulanpuoleiseen seinään kaulan suuntaan,
34 mm välein (`claw_screw_spacing`, Gotohin clawn) ja oletuksena kolon
puolessa välissä takapinnasta (`claw_screw_height`); ne näkyvät
FreeCAD-mallissa, plan-kuvassa ja DXF:n `SIDE_HOLES`-tasolla, ja ne
tarkistetaan pysymään rungossa ja irti muista koloista. 7- ja 8-kielisen Floydin piirroksessa ei
ole jousikoloa syvempää taskua; jos lohko koskee syvässä divessä, `block_pocket_depth`
28,19 (6-kielisen piirroksen) jyrsii sen kolon peräpäähän kannen alle.

Ibanez Lo-Pro Edge + Lion's Claw (`LoProEdgeSpec`, `kind` "lo_pro_edge",
vain 6 kieltä): upotettu Lo-Pro Edge jyrsittynä kuten Ibanez JEM777:ssä,
oletusmitat luettu JEM777:n rungon mittapiirustuksesta, rakenne kuin
Floydissa. Kaksi Ø 11 tapin reikää 74 mm välein, 7 mm upotuksen etuseinän
takana ja 38 mm syvät pinnasta (piirustuksen 32 hyllyn alle). Upotus 95 mm
leveä ja 6 mm syvä koko alaltaan, täysleveänä 43 mm ja sitten 74 mm
leveänä 74 mm:iin etuseinästä; 18 mm tappihyllyn takana se syvenee 12
mm:iin portaana, ja sen läpi 25 mm pitkä ja 30 mm syvä lohkon kolo (33 mm
bassopuolelle ja 45 mm diskantti- eli kampipuolelle keskilinjasta, R10
kulmat), joka avautuu jousikoloon. Lion's Claw: kuusi 10,8 mm leveää uraa
vierekkäin, yksi kunkin kielen hienosäätimen alla, lohkon kolon
puolivälistä alkaen 16 mm syviä hienosäätimien kohdalla ja sitten
kauhaistuina: ne nousevat upotuksen pään takana puusta neljännesympyrän
kaarena, jonka säde on niiden syvyys (kuin jyrsin nostettaisiin kaarena
ylös), ja päättyvät pinnassa puoliympyrään 52 mm lohkon kolon takareunan
takana (piirustuksen 31 + 21: kaari ja terän säde hienosäätimien osan
takana). Missä urat nousevat, niiden väliin nousee harjanne, urien
päissä pintaan asti: kynnenjäljet (`ScoopedGrooves`). Vetäessä kampea
ylös hienosäätimet painuvat uriin. Urat saavat alkaa upotuksen sisältä
ja nousta sen ulkopuolelle, koska ne ovat yhteisellä alueella upotusta
syvempiä. `Body_top` jyrsii täyssyvän osan tasaterällä, ja
`Body_top_edges` rouhii ja viimeistelee kauhan pallopäällä kaulan
suuntaisin vedoin; FreeCAD-malli lofttaa jokaisen uran terän radan
mukaan. Takaa jousikolo 21 mm syvä, 3 mm kannen upotus, takapää 43,5 mm
tappien takana; piirustus ei näytä siitä enempää, joten pituus ja leveys
ovat Floyd Rosen piirroksen (123,19 × 56,64 mm), eikä lohkotaskua.
Takasyvyydet on asetettu 1,75" rungolle: paksumpi runko syventää
jousikoloa erotuksen verran. Piirustuksessa ei ole tallalinjaa:
`pivot_offset` asettaa tapit kuten Floydissa 11,9 mm skaalalinjan eteen;
tarkista tallan intonaatiovara ennen jyrsintää. `treble_side` siirtää
lohkon kolon kammen puolelle (vasenkätisellä toisin päin), ja
lukkosatula "auto" on Floyd Rose R2.
 Basson oletukset:
4 kieltä, 34" (863,6 mm) skaala, 21 nauhaa, satula 38 mm ja kanta 62 mm,
paksuudet 21 / 23 mm ja kanta 22 mm, otelaudan säde 305 mm, kielijako 10 mm
satulassa ja 19 mm tallassa, neljä 19 mm viritinreikää rivissä 38 mm välein
ja 20 mm reunasta, Precision-mikki kaulassa ja Jazz-mikki tallalla (kolot
Warmothin piirustusten mukaan: J 96 × 20 mm, kummassakin kyljessä kaksi
pyöreää koloa, joissa ruuvien paikat mikin kylkien ulkopuolella (94,4 × 18,2 mm
mikki mahtuu niiden väliin); P kaksi 58 × 28,5 mm kelaa, joiden molemmissa päissä pyöreä
ruuvikorva, yhteensä neljä),
nelikielinen läpimenevä talla ja Jazz Bass -henkinen runko, jonka
kaulapultit ovat 56 mm välein kaulan suunnassa (`body_neck_bolt_spacing_x`;
kaulataskun suun puoleinen pari on lähellä rungon reunaa, ja taaempi pari
on 5 mm taskun päästä (`body_neck_bolt_end_wall`), jolloin sen holkit ovat
kokonaan taskun kohdalla). Stratocaster-pohjassa pultit ovat samoin, ja
Jackson RR -pohjassa etummainen pari on niin ulkona kuin kapeat siivet
sallivat (bassopuolella 50 mm, diskanttipuolella 44 mm kannan päästä). Mikkityypit ovat
valittavissa kummallekin paikalle (humbucker, Jazz Bass, Precision Bass,
bassohumbucker tai ei mikkiä). Bassoarvot ovat lähtöarvoja.

## Vasenkätinen

Kaikki runkopohjat ja oletuskaula on piirretty oikeakätisiksi: edestä
katsottuna lapa vasemmalla bassopuoli, pitkä sarvi ja kytkin ovat −Y:ssä,
säätimet ja jakki +Y:ssä. `handedness = "left"` (lomakkeen Instrument-
ryhmässä) rakentaa soittimen peilikuvan keskilinjan yli, ja suunnitelma
tallennetaan edelleen piirrettynä, joten sama suunnitelma ja pohja käyvät
kummallekin kädelle:

- rungon muoto (`mirrored_shape`): kytkin, potentiometrit, jakki ja sen
  suunta, säädinkolon siirto ja kulma, kaulapultit, paristokotelo ja sen
  kulma, piirretty suojalevy, kyynärviiste ja mahaviiste peilataan, ja
  piirretyt vakiomuodot (Design by Jone -ääriviiva, mantelikolo ja sen
  kansi) `mirrored`-lipulla;
- bassopuoli (`bass_sign`): mikit ja niiden vino, talla (Tune-o-maticin
  taaempi bassotolppa), viuhkanauhojen pitkä puoli, nauhat, otelaudan
  merkit, lavan virittimet, automaattinen suojalevy ja viisteet;
- Floyd Rosen vipupuoli (`treble_side`);
- piirretty lavan kärki ja lavan tekstin paikka. Teksti ladotaan
  uudestaan, sitä ei peilata: se kulkee kulmassa 180° −
  `headstock_engraving_angle`, joten se on oikeakätisen tekstin peilikuvan
  paikalla, kirjainten yläreuna samalla puolella, ja luettavissa.

Runko- ja lapaeditori piirtävät suunnitelman piirrettynä ja näyttävät sen
peilattuna vasenkätiselle (yksi käännetty SVG-ryhmä, jonka läpi myös
raahaus luetaan); editorin tekstin esikatselu on rakennettu teksti
peilattuna takaisin, joten se näkyy luettavana. Aiemmin koodi ja
dokumentit kutsuivat oletusta virheellisesti vasenkätiseksi.

## Tyylit

Soitinvalinnan alla on tyylivalinta (*Style*), pieni kuva jokaisesta
mallista, helppo tapa aloittaa, kun asetuksia on paljon: yksi valinta asettaa koko soittimen, eli
runkopohjan, kaulapohjan (tai soittimen oman kaulan) ja niihin kuuluvat
asetukset (mitta, nauhat, mikit, talla, säätimet, kaulan kiinnitys ja
inlayt). Tyylit ovat mallinnoksia tutuista soittimista, eivät valmistajien
omia: Design by Jone (6-, 7- ja 8-kieliset), Fender Stratocaster (647,7
mm, 22 nauhaa, SSS, kiinteä talla, säätimet Strat-suojalevyssä,
Strat-jakki, kaulalevy, käsinoja- ja vatsaviiste, pyöreä kanta,
pisteet), Fender Telecaster (SS, Tele-säädinlevy, kuppijakki), Gibson
Les Paul (628,65 mm, liimattu kaula, HH, Tune-o-matic, Gibson-säätimet,
kaareva kansi, trapetsit), Gibson SG, Flying V ja Explorer, Jackson RR
(6–8 kieltä, läpikaula, HH, Floyd Rose soittimen kielimäärälle,
sharktooth), ESP LTD Alexi Hexed (6 ja 7
kieltä), B.C. Rich Mockingbird, Music Man Axis (647,7 mm, 22 nauhaa, HH
kuvan paikoilla, Floyd Rose ja sen R2-lukkosatula, yksi volume ja
kytkin sen vieressä, pisteet), ESP Snakebyte (käyttäjän piirustuksesta:
628,65 mm, 22 nauhaa, liimattu kaula, HH, Tune-o-matic, kaksi potikkaa
ja kytkin samassa kolossa, käärme 12. nauhalla) ja Fender Jazz Bass (4- ja 5-kieliset
bassot, JJ, Jazz Bass -säädinlevy, piirretty suojalevy). Vain soittimelle
sopivat tyylit näytetään. Valinta (kysytään ensin, jos arvoja on
muutettu) palauttaa kaikki asetukset soittimen oletuksiin ja asettaa
tyylin omat, ja kitaran nimi säilyy; sen jälkeen voi rakentaa heti tai
muuttaa mitä haluaa.

Helppo tila (*Easy mode*, tyylivalinnan alla) piilottaa pitkän
asetuslomakkeen, editorien *Settings*-osiot ja *Settings*-linkin: näkyviin
jäävät soitin, tyyli, kitaran nimi, skaalan pituus, piirtoeditorit,
*Build* ja tulos, eli valitse tyyli ja rakenna. Valinta muistetaan selaimessa (oletuksena pois),
ja `/` (asetuksen haku) poistuu helposta tilasta. Ruksi *Neck-through*
tekee kaulasta läpikulkevan (`webapp.neck_through_changes`): liitos
`neck_through` ja samalla se, mitä läpikulkeva kaula ei voi pitää —
pyöreä kantapää (`neck_heel_end`) suoraksi, kaulalevy hylsyiksi
(`body_neck_plate` "ferrules") ja kannasta ilman spoke wheeliä säädetty
rauta lavasta säädettäväksi. Ruksin poisto palauttaa ne entisiksi (tai
liitoksen oletukseen). Näin jokainen tyyli rakentuu läpikulkevalla
kaulalla.

## Terävät kulmat ja suorat välit piirroksissa

Jokaisessa piirtotyökalussa pisteiden välin voi tehdä suoraksi ja
terävän piirroksen pyöreäksi. Kaarevat viivat (rungon ääriviiva,
pleksi, humbuckerin kehys, käsinojaviisteen, vatsaviisteen ja kannan
viisteen viivat sekä lavan reunat ja kärki) kulkevat pyöreästi
pisteidensä kautta: kahvan tuplaklikkaus tekee pisteestä terävän kulman
(tumma kahva; uudestaan pyöreä), ja viivan Shift-klikkaus tekee
lähimmästä välistä suoran, molemmat päät kulmiksi (uudestaan kaareva).
Kulma tallentuu pisteen kolmanneksi alkioksi `[x, y, "corner"]`: viiva
lähtee siitä kohti seuraavaa pistettä ja tulee siihen edellisestä, joten
kahden kulman välillä se on suora. Lavan kärjen kulma on reunan viimeinen
piste, joten kulma siinä tekee kärjen lähdöstä reunalta terävän.
Monikulmiot (porrastetun kannen viivat, piirretty kaularaudan kansi ja
piirretty inlay) ovat päinvastoin suoria kulmiensa välillä: kulman
tuplaklikkaus pyöristää viivan sen kautta (`[x, y, "round"]`, kahva
ympyränä tai vaaleana), ja sivun Shift-klikkaus kaartaa sen, molemmat
päät pyöreiksi. Raahaus säilyttää pisteen merkinnän. Rakennus,
FreeCAD, CAM, SVG/DXF-pohjat ja editorit piirtävät saman viivan;
merkinnättömät pisteet antavat täsmälleen saman viivan kuin ennen, ja
muu merkintä hylätään kentän nimeten.

## Liimattu kaula

`neck_joint = "set"` liimaa kaulan kantapään taskuun Gibson-tyylisesti
pulttaamisen sijaan: ei kaulapultteja eikä hylsyjä, ja tasku on vain
`set_neck_glue_gap` (0,05 mm) sivulle kantapäätä leveämpi tiukkaa
liimasaumaa varten (pulttikaulan tasku 0,15 mm). Kaulan kulma toimii
kuten pulttikaulassa (taskun pohja viettää; esim. Les Paulin 4°). Kaula
ei enää irtoa, joten kantapäästä säädettävä kaularauta vaatii
säätöpyörän, jota käännetään rungon loven kautta; kaulan muistiinpanot
neuvovat liimaamaan ja puristamaan kaulan paikalleen, kun se on valmis ja
nauhoitettu. Pitkää, kaulamikin alle ulottuvaa kielekettä (long tenon)
ei mallinneta.

## Läpikaula

`neck_joint = "neck_through"` jatkaa kaula-aihion rungon läpi: rungon
ääriviiva kahden liimalinjan `Y = ±neck_through_width / 2` välissä on
kaula-aihion **keskiosa**, niiden ulkopuolella kaksi **siipeä**
(`Wing_bass`, `Wing_treble`), jotka jyrsitään kukin omasta aihiostaan ja
liimataan keskiosan kylkiin. Tyhjä `neck_through_width` tekee keskiosasta
niin leveän, että mikkien ja tallan kolot ja reiät (ja kaulan kanta)
mahtuvat siihen 3 mm (`NECK_THROUGH_MARGIN`) puuta vierellään: kahdella
humbuckerilla 92 mm, Tune-o-maticin kanssa 99 mm. Rungossa ei ole
kaulataskua eikä kaulapultteja. Kaulan selkä pitää D-profiilinsa ja
laskeutuu sitten rungon paksuuteen `neck_through_heel_ramp` (40 mm)
matkalla, saavuttaen sen siinä, missä runko kohtaa kaulan kyljet. Kaulan
kulmaa ei ole (Tune-o-maticin automaattinen 2° on tässä 0), ja
kantapäästä säädettävä kaularauta vaatii säätöpyörän, koska kantapään
mutteri jäisi keskiosan sisään. Päätön kaula on toistaiseksi vain
pulttikaulana.

Jokainen osa jyrsitään vähän osaa suuremmasta aihiosta: se saa jokaisen
siihen ulottuvan kolon ja reiän kokonaan (liimalinjan ylittävä säädinkolo
jyrsitään kumpaankin osaan, toinen puoli kummankin hukkapuuhun),
kaareutuksen ja viisteet kokonaan, kaiverruksen ulottuvilta osin ja
reunan pyöristyksen ja reunanauhan ääriviivaa pitkin, joka jatkuu 12 mm
liimalinjan yli hukkapuuhun — liimapinnat jäävät suoriksi. Ääriviivan
profiili lopuksi leikkaa hukkapuun pois.

Kaula-aihio on läpikaulassa tasan rungon paksuinen ja ulottuu lavan
kärjestä rungon häntään (ohjaustapit lavan kärjen eteen ja keskiosan
hännän taakse). Sen selkä jyrsitään vain kaulan ja lavan leveydeltä ja
vain rungon alkuun asti; `Neck_back_outline` leikkaa koko ääriviivan
täyteen syvyyteen kielekkeineen. Keskiosan kolot jyrsitään rungon
ohjelmilla samoilla tapeilla (`Neck_block_top` ym. yläpuoli ylöspäin,
`Neck_block_back...` kaulan selän jälkeen). Siivet saavat rungon ohjelmat
omille aihioilleen (`Wing_bass_...`, `Wing_treble_...`), tapit kunkin
siiven keskilinjalle. FreeCAD-malli rakentaa rungon kokonaisena ja jakaa
sen liimalinjoja pitkin: `Neck_block` (yhtä puuta kaulan kanssa, oma
objektinsa, koska kaulan loftin pinnat ovat keskiosan ylä- ja alapinnan
tasossa ja yhdistäminen epäonnistuu), `Wing_bass` ja `Wing_treble`.
Plan-kuva ja runkoeditori piirtävät keskiosan vähän tummempana.


### Yksiosainen

`neck_joint = "one_piece"` jyrsii kaulan ja koko rungon samasta
aihiosta: kuin läpikaula, jonka keskiosa on koko runko, ilman siipiä ja
liimasaumoja. Aihio ulottuu lavan kärjestä rungon häntään ja on rungon
levyinen (oletuskitara 995 × 364 × 44 mm, Les Paul -pohja 1053 × 398 mm).
Kaula-aihion ohjelmat jyrsivät rungon kolot samoilla tapeilla
(`Neck_body_...`) ja koko ääriviivan täyteen syvyyteen. FreeCAD-mallissa
runko on yksi objekti (`Body (one piece with the neck)`). Samat
rajoitukset kuin läpikaulassa: ei kaulan kulmaa, ei kantapäähän jäävää
säätömutteria eikä päätöntä kaulaa.
## Kaulan kiinnitys

Neljä kaulapulttia rungon takaa: holkkiupotus Ø 14 mm, 5 mm syvä, ja sen
pohjasta Ø 5 mm pulttireikä kaulataskuun. Paikat kaulan suunnassa tulevat
rungon muodosta (`neck_bolts`), muuten 32 mm välein heel-päädyn lähellä.
Takimmaiset pultit ovat niin lähellä kaulataskun päätä kuin 3 mm puuta
pultin reiän ja kaulan pään välissä sallii (`body_neck_bolt_end_wall`,
5,5 mm päädystä), jotta pultit ovat mahdollisimman kaukana toisistaan
kaulan suunnassa ja pitävät kaulan paremmin; lähemmäs ei mikään pultti
saa tulla.
Poikittain jokainen pultti siirretään niin lähelle kaulan reunaa kuin voi,
jotta ne pysyvät kaukana kaularaudasta: reiän ja kaulan reunan väliin jää
5 mm (`body_neck_bolt_edge_wall`), tai cutawayn kohdalla holkin ja rungon
reunan väliin 1 mm puuta. Holkki saa ulottua kaulataskun ohi, mutta sen on
oltava rungossa. Kaularaudan kanavaan tai mutterin taskuun jää vähintään
3 mm ja holkkien väliin 1 mm. Design by Jone -rungossa diskanttipuolen pultit
ovat syvän cutawayn takia kannan pään lähellä (x = −24 ja −6). Piirtoeditorissa
pultteja voi raahata kaulan suunnassa. Jos pultille ei ole tilaa siellä,
mihin se on pyydetty (raahattu cutawayn ohi tai tallennettu niin),
editori piirtää sen silti sinne siirtämättä ja kertoo syyn punaisella,
jotta sen voi raahata paikkaan, johon se mahtuu; rakennus hylkää sen
sillä välin. Sivua ladattaessa palautettu tai tiedostosta ladattu
suunnitelma ei kuitenkaan koskaan jää virhetilaan: kaikki, mikä näkyisi
editoreissa punaisena (virhe, pultti ilman tilaa, ääriviivan ulkopuolelle
jäävä osa), palautetaan oletukseen. Ensin palautetaan kenttä, jonka arvoa
ei voi lukea, sitten muutetuista asetuksista ne, jotka ongelman
aiheuttavat (haetaan kokeilemalla, todennäköisimmät ensin, ja turhat
palautukset perutaan). Tilarivi nimeää palautetut asetukset, ja Undo
perii ne.

## Kontrollit ja kannet

Kontrollikolot valitaan (`body_controls`): Design by Jone -manteli kahdella
potikalla (oletus), Gibson-tyylinen kolo neljällä potikalla, takakolo kolmella
potikalla rivissä, superstrat-takakolo (Ibanez RG / Jackson: 112 × 40 mm kolo,
jossa 5-asentoinen teräkytkin ja volume- ja tone-potikat; kytkin on 54 × 16 mm
syvemmässä taskussa, jonka päälle jää 4 mm kantta, sen vipu nousee kannesta
27 × 6,5 mm raon läpi, joka jyrsitään ylhäältä 1 mm taskuun asti, ja sen kaksi
#6-32-ruuvia menevät kannen läpi Ø 3,6 rei'istä 41,28 mm välein), yksi
volume-potikka (56 × 34 mm kolo; pyöreä kytkinkolo vain, jos mikkejä on
useampi), aktiivibasson takakolo neljällä potikalla 28 mm välein (130 × 44 mm,
tilaa esivahvistimelle; akku akkukoteloon), Telecaster-tyylinen kontrollilevy
rungon päälle upotettuna (2 potikkaa ja teräkytkimen aukko), Jazz Bass
-tyylinen levy (150 × 36 mm upotus, 112 × 26 mm kolo, 3 potikkaa 32 mm välein,
kaksi ruuvia 124,5 mm välein; `body_jack` "plate" tuo jakin levyyn potikoiden
taakse, eikä reunasta porata mitään) tai ei kontrolleja. Gibson-, manteli-,
rivi- ja yhden potikan koloissa on myös pyöreä kytkinkolo. Ohjainkolon voi kääntää (`control_angle_degrees`) kolon keskipisteen ympäri kansineen ja potikoineen (Tele-levy ruuveineen ja teräkytkimen aukkoineen); akun kotelolla ja jakilla on omat kulmansa, pyöreitä koloja ei käännetä. Runkoeditorissa kääntö tehdään Shift-raahauksella, ja uusi piirtopiste lisätään klikkaamalla ääriviivaa. Ohjainkoloa ja sen kantta voi venyttää tai lyhentää pituusakselinsa suunnassa (`control_stretch`, mm keskeltä molempiin päihin puoliksi); päät säilyttävät pyöristyksensä, leveys ei muutu, ja Gibson- ja rivikolon reunimmaiset potikat sekä Tele-levyn ruuvit, kytkinaukko ja takimmainen potikka siirtyvät päiden mukana. Liian lyhyeksi kutistettu kolo hylätään. Samoin kolon ja kannen voi leventää tai kaventaa poikittain (`control_stretch_across`); Gibson-kolon potikkarivit siirtyvät kauemmas toisistaan, ja rivikolon sekä Tele-levyn päät pysyvät puoliympyröinä. Kolon on oltava vähintään 16 mm leveä (minipotikan runko). Editorissa kannen päissä ja sivuilla on neliökahvat: kahvaa raahatessa vastakkainen pää tai sivu pysyy paikallaan. Mikkivalitsimeksi valitaan (`body_switch`)
3-asentoinen vipukytkin (oletus, 1/2" eli 12,7 mm reikä) tai mikro- eli
minivipukytkin (1/4" eli 6,35 mm reikä); `body_switch_shaft_hole_diameter`
antaa reiän käsin. Kolot ajetaan omissa ohjelmissaan
(`Body_back_controls.nc`, Telellä `Body_top_controls.nc`). Jos Gibson- tai
rivikolo osuisi syvään yläpuolen koloon (esim. Floydin hienosäätimien
kolo) niin, ettei välissä jää puuta, kolo potikoineen ja kansineen siirtyy
lähimpään vapaaseen paikkaan, enintään 20 mm ulospäin ja kaulan suunnassa. Kansien ruuvit
(4 kontrollikanteen, 3 kytkinkanteen) merkitään kansiupotuksen reunalle Ø 3 mm,
1 mm syvä. Jokainen kansi ja kontrollilevy saa oman `Cover_<nimi>.nc`
-ohjelmansa pleksistä tai muovista leikattavaksi: 3 mm terä, reiät ja aukot
ensin, sitten ulkoreuna 0,2 mm upotusta pienempänä neljällä pidikkeellä;
nollapiste kannen keskellä levyn pinnalla.

Yksittäisen elementin (esim. ensimmäisestä jyrsinnästä unohtunut
paristokotelo) voi jyrsiä erikseen: runkoeditorissa elementti raahataan
*Create NC file* -painikkeeseen, ja siitä tehdään omat ohjelmat
(`Feature_<nimi>_top` / `_back`, pienet reiät omanaan, kansi `Cover_…`),
joiden nollapiste on elementin keskellä eikä ohjaustapeissa. Takapuolen
elementti jyrsitään runko käännettynä keskilinjan ympäri kuten `Body_back`.
Myös pleksin voi raahata reunastaan *Create NC file* -painikkeeseen:
siitä tulevat ruuvien merkit runkoon pleksin keskeltä nollattuina ja
`Cover_pickguard`-ohjelma. Muualle raahattuna koko pleksi siirtyy.

Pleksi (`body_pickguard`, oletuksena pois) leikataan levystä
(`body_pickguard_thickness` 2,5 mm) omana `Cover_pickguard.nc`-ohjelmanaan.
Automaattisena se on 6 mm rungon ääriviivan sisäpuolella, jättää
kaulalle loven ja ulottuu tallaan asti (vähintään 3 mm viimeisen mikin
yli). Pidemmän sakaran
puolella pleksi ei seuraa sakaraa: reuna kulkee 8 mm mikkien ohi tallalta
kaulalle ja levenee tallaa kohti. Tyyli (`body_pickguard_style`)
määrää loput: `stratocaster` (oletus, mitattu Straton HH-pleksistä) –
kieleke kaulan vieressä 34 mm eteenpäin, reuna levenee 25 mm
ensimmäisen mikin päästä viimeisen mikin keskelle ja lyhyemmän sakaran
puolella pyöristetty häntä 55 mm tallan etureunan ohi; `superstrat` –
10 mm kaulan vieressä, reuna kaartuu mikkien välissä 5 mm sisään ja
levenee viimeisestä mikistä tallaa kohti 9 mm; `sg_small` ja
`sg_batwing` piirtävät SG:n omat pleksit SG-pohjalle mittapiirroksista
(`body_shapes.SG_PICKGUARDS`, viisteiden sisäpuolelle): '61:n pieni
pleksi diskanttipuolella noin 176 × 92 mm, kieleke mikkikehysten välissä
ja kärjet sarvea ja kytkintä kohti, sekä vuoden 1966 jälkeinen batwing
noin 200 × 190 mm, kieleke kaulalla, kaarevat lovet molempien
cutawayden kohdalla, mikit aukoista ja Tune-o-maticin tapit pleksin
läpi (sitä ei porrasteta tallan ympäri). SG-tyylissä on pieni pleksi.
Mikin kehysten (`body_pickup_frame`) kanssa pleksi kohtaa kehykset ilman
näkyvää puuta (`pickguard.meeting_frames`): kehyksen vieressä
(pieni pleksi) pleksin reuna kulkee kehyksen reunaa pitkin ja sulkee alle
6 mm:n raot (`FRAME_REACH`), jolloin kieleke ulottuu kehyksestä toiseen;
kehyksen alla (batwing) pleksi ulottuu koko kehyksen alle. Pleksin ruuvit
väistävät kehyksiä, ja runkoeditori piirtää pleksin leikattuna. Lyhyemmän
sakaran puolella pleksi seuraa rungon reunaa sakaran kärkeen ja
cutawayta pitkin takaisin kaulan loveen (ilman cutawayta se jatkuu
kaulan viereen niin pitkälle kuin puuta on); jos bassopuoli on tämä
puoli, reuna kaartuu 40 mm matkalla 8 mm mikkien ohi. V-mallissa
(Jackson RR) sakarat ovat tallan taakse ulottuvia siipiä: pidemmän siiven
puoli lasketaan pidemmäksi sakaraksi, ja lyhyemmän siiven puolella
pleksi jatkuu siipeä pitkin 100 mm tallan etureunan ohi, sisäreuna
V-loven mukaisesti ja pää pyöristettynä. Tallan kohdalla pleksi jatkuu
vähintään 12 mm tallan etureunan ohi tallan molemmin puolin.
Strato-pohjassa on valmiina piirretty pleksi, joka on jäljitetty Straton
HH-pleksin kuvasta ja sovitettu runkoon. Jazz Bass -pohjassa on sama
pleksi sovitettuna bassoon: venytetty kaulataskun päästä tallan
etureunaan, levennetty bassomikeille (kattaa kaikki bassojen
mikkiasetukset, myös 5-kielisellä), tallan ruuvien ohi ja yläreunasta
tuotu 6 mm rungon reunan sisäpuolelle; pieni sakara on muotoiltu
käsin editorissa. Design by Jone -pohjassa on sama pleksi Straton
mittakaavassa, ja se seuraa sakaran ja syvän cutawayn kohdalla rungon
reunaa 6 mm sisäpuolella; sitä on muotoiltu käsin niin, että sakaran
kärki kulkee rungon suuntaisesti ja potikat jäävät pleksin ulkopuolelle.
Jackson RR -pohjassa on editorissa piirretty pleksi: pidemmän siiven
puolella kapea kaista mikkien ohi, lyhyemmän siiven puolella pleksi
jatkuu siipeä pitkin kohti sen kärkeä (potikat menevät pleksin läpi).
Les Paul -pohjassa on samoin piirretty pleksi: diskanttipuolella
cutawayn sakaran ympäri, bassopuolella leveten tallaa kohti (ensimmäinen
potikka menee pleksin läpi). Piirretty pleksi on piirretty yhdelle
tallalle; muu talla kierretään: missä pleksi menisi tallan jyrsintöjen
ja reikien päälle (3 mm välys, mutta lovi alkaa aikaisintaan 3 mm
viimeisen mikin takaa), se leikataan suorakaiteen muotoisella lovella
tallan ympäri. Kahler 7300:n levy on joka suuntaan 5 mm jyrsintää
isompi (`plate_overhang`, editorissa katkoviivalla); pleksi jättää
tilaa koko levylle. Kaikki pleksit kiertävät kannasta säädettävän
kaularaudan säätökolon kaulataskun päässä (vähintään 2 mm välys), jotta
säätöpyörää voi kääntää pleksi paikallaan. *Auto pickguard* vaihtaa
kummankin automaattiseen. Piirretyn pleksin on peitettävä pleksiin asennettujen
kontrollien kolo, muuten rakentaminen pysähtyy virheeseen. Runkoeditorissa sen kahvoja voi raahata, reunaa
klikkaamalla lisätä pisteen ja Alt- tai oikealla klikkauksella poistaa
(`pickguard_points`, *Auto pickguard* palauttaa automaattisen); aukot ja
reiät näkyvät pleksissä. Pleksiin tulee suorakaiteen muotoinen, mikin kokoinen aukko
jokaiselle valitun mikkiasetuksen mikille (P-mikille yksi kummallekin
kelalle), reiät sen alle jääville potikoille ja kytkimelle sekä ruuvit
reunaa kiertäen (runkoon 1 mm merkit). Kontrolliasettelu `pickguard`
kiinnittää kolme potikkaa ja 5-asentoisen teräkytkimen pleksiin
Strat-tyyliin; niiden alle jyrsitään kolo rungon päältä, eikä takakoloa
tule, ja pleksi jatkuu tallan ohi kontrollien puolella ja ulottuu
kontrollien kohdalla 12 mm niiden ohi. Asettelu tuo pleksin mukanaan
(`body_pickguard` päällä tai ei; web-lomake laittaa sen päälle). Jos
piirretty pleksi ei peitä koloa (pohjien pleksit on piirretty niiden omille
takakoloille), tilalle tulee automaattinen pleksi, ja runkoeditori kertoo
siitä. Jos muodon potikoiden paikka vie kolon liian lähelle reunaa (pleksin
on ulotuttava 6 mm kolon yli 6 mm:n reunavaran sisällä) tai alle 3 mm:n
päähän kaulataskusta, mikeistä tai tallasta, kontrollit siirtyvät
lähimpään sopivaan paikkaan (enintään 40 mm) ja tarvittaessa kääntyvät
(enintään 30°, esim. Jackson RR:n siipeä pitkin). Ne mahtuvat pleksin alle
kaikilla pohjilla.

Humbuckerin kehys (`body_pickup_frame`, oletuksena pois) on levy
jokaisen humbuckerin ympärillä, leikattuna levystä
(`body_pickup_frame_thickness` 2,5 mm) omana `Cover_<asema>_pickup_frame.nc`-
ohjelmanaan: `ring` (tavallinen pyöristetty suorakaide 49 × 106 mm,
kulmat 6 mm, kuten mikkirengas), `horns` (päissä sarvet kaulaa kohti,
tallan puoli pyöreä) tai `hook` (bassopää koukulla, diskanttipäässä pitkä
sarvi). Kaksi jälkimmäistä on jäljitetty rakentajan piirroksesta (`humbframes.dxf`): viivat olivat
kynänvetoja, joten niiden ulkoreuna on otettu, ja piirros on skaalattu
niin, että sen kolo on humbuckerin, 70,5 mm kielten poikki (sarvikehys
57 × 163 mm, koukkukehys 57 × 146 mm). Kolo ei ole piirroksen vaan mikin
oma, sama kuin pleksin aukko (`pickup_openings`, 70,5 × 39 mm, 7- ja
8-kielisellä pidempi). Kehyksen ääriviiva on suljettu Catmull-Rom-käyrä
pisteidensä kautta (kuten runko), ja jokaisella mikillä on oma
(`body_neck_frame_points`, `body_middle_frame_points`,
`body_bridge_frame_points`; tyhjä = tyylin oma). Kehys kääntyy mikin
mukana, levenee 7- ja 8-kielisen mikin mukana ja peilautuu
vasenkätisessä. `body_pickup_frame_direction`: `auto` (oletus) sarvet
kaulaa kohti, käännettynä ympäri jos vain niin mahtuu; `neck` tai
`bridge`. Kiinnitys neljällä ruuvilla, kaksi kummankin mikin korvakkeen
ulkopuolella, kaulan suunnassa niin kaukana toisistaan kuin kehys antaa
(vähintään 8 mm) ja kehystä 4 mm joka puolella (renkaassa kulmissa,
±20 mm kaulan suunnassa ja 48 mm poikki):
3,2 mm reiät kehyksessä ja esiporaukset runkoon (`Body_top_small_holes`),
ja kaksi 6,5 mm reikää mikin korkeusruuvien kohdalla säätöä varten.
Kehyksen on oltava rungon tasaisella pinnalla (2 mm reunasta, tai 1 mm
pyöristyksen ohi), ulotuttava 1 mm aukon ohi joka puolella ja oltava irti
kaulasta (kaulataskusta; läpikaulassa otelaudan päähän asti), tallasta,
muista mikeistä ja kehyksistä, päällä olevista kontrolleista ja
kaularaudan säätölovesta. Tyylin kehys, joka ei mahdu kumminkaan päin,
sovitetaan automaattisesti: pisteet tihennetään 6 mm:n väleihin, este-
alueelle (1 mm marginaali) tai rungon reunan yli osuvat pisteet siirretään
lähintä tietä ulos (tai kohti aukkoa), väliin lisätään pisteitä missä
käyrä vielä osuu, ja muualla muoto säilyy; kaulamikin kehys lovetaan
näin kaularaudan säätöloven ja leikkauksen ympäri kaikilla pohjilla.
Piirrettyä kehystä ei sovita; runkoeditori piirtää sopimattoman kehyksen
punaisella syyn kera (esim. 7-kielisen hardtail-tallan edessä ei ole
tilaa), ja build hylkää sen. Kehyksen pisteet piirretään runkoeditorissa
muiden kahvojen päälle, joten niitä voi raahata kaulan ja reunan
vieressäkin. Runkoeditorissa kehyksen pisteitä
raahataan (reunaa klikkaamalla lisätään piste, Alt/oikea klikkaus
poistaa), ja tyylin vaihto palauttaa tyylin oman muodon.

Kaulamikin kehys kaulan vasteena (`body_neck_pickup_against_neck`,
oletuksena pois): kaulahumbuckerin kehys nojaa otelaudan päähän ja määrää
kaulan paikan ja mensuurin kaulataskun päätyseinän sijaan. Kaulatasku jatkuu
kehyksen alla mikin koloon yhtä leveänä ja syvänä, yhtenä jyrsintänä, joten
terä ei jätä taskuun pyöreitä kulmia. Mikin paikka lasketaan kehyksestä:
tässä leikattu kehys omalla reunallaan, ostettu kehys puolella leveydestään
kielten suunnassa (`body_neck_pickup_ring_width`, 45 mm).
Vaatii suoran kannan taskussa ja humbuckerin kaulamikiksi; muuten asetus ei
tee mitään.

Valinnainen liekkikuvioinen hihnanohjain (strap guide, `body_strap_guide`,
oletuksena pois) ruuvataan rungon taakse: hihna kulkee takapintaa pitkin
sen alta eikä roiku reunan hihnanapista. Tyyli on Design by Jone -kitaran
ohjaimen, piirretty sen valokuvista: kolme levystä leikattua osaa (muovia,
vaneria tai kovaa puuta), kukin omana `Cover_strap_guide_*.nc`-ohjelmanaan.
Päällä on kapea levy, 10 mm leveä palkki, jonka päät kapenevat liekin
kieleksi (`PLATE_END`), ja sen alla kummassakin päässä välikappale, liekki,
joka ulottuu palkin pään ohi (`FLAME_END`: pitkä kieli 39 mm hihnan kanavan
ohi, lyhyt kieli ylös ja ulos ja toinen alas ja ulos). Välikappaleet ovat
yhtä paksuja kuin hihnan tarvitsema tila (`body_strap_guide_gap`, 3 mm), ja
ohjain on hihnan molemmin puolin sama, peilattuna. Hihna (`body_strap_width`,
25 mm kuten kuvatussa, ja 2 mm väljyys kummallekin puolelle) kulkee palkin
alta välikappaleiden välistä. Levy on 3 mm (`body_strap_guide_thickness`);
ohjain on oletuksena noin 108 × 21 mm ja levy 70 × 10 mm. Kumpikin ruuvi
menee välikappaleen läpi 3,5 mm reiästä 3,5 mm kanavan reunasta, ja niiden
3 × 12 mm esiporaukset (`body_strap_guide_screw_diameter`, `_depth`)
porataan `Body_back_small_holes`-ohjelmassa.
Ajatus on, että hihna lähtee tavallisesta napistaan ja kulkee kuten
aina, mutta ohjaimen läpi: hännän keskeltä (plektrakäden puolelta) se
kulkee takapinnan yli bassopuolen reunaa kohti, ja ohjain lähellä reunaa
pitää sen takapintaa vasten ja kääntää sen lähes suoraan ylös reunan yli
(80° kaulan akselista) soittajan selän taakse; palkki on poikittain
tähän, lähes kaulan suuntainen. Paikka on rungon muodossa
(`strap_guide_offset`, `strap_guide_y`, `strap_guide_angle_degrees`).
Design by Jonessa se on siellä, missä kitarassa (luettu takapuolen
valokuvasta): 216 mm kannasta taakse, 106 mm bassopuolelle, napista
lähtevän hihnan linjalla (61° kaulan akselista), palkki −10°. Tyhjänä
(muut pohjat) ohjain sijoitetaan napista (siitä, missä häntä ylittää
keskilinjan) lähtevän hihnan linjalle niin lähelle bassoreunaa kuin
mahtuu: kokeillaan linjan kulmat `STRAP_GUIDE_STRAP_ANGLES` kaulan
akselista bassopuolelle (60° ensin kuten kitarassa, sitten 50, 70, 40, 80
ja 30) ja kullakin linjalla kohdat bassoreunalta takaisin nappia kohti
6 mm välein mutta vähintään 30 mm napista, palkki poikittain hihnan
lähtösuuntaan (`STRAP_GUIDE_EXIT_ANGLES`, 80° ensin), ja valitaan
ensimmäinen, jossa ohjain pysyy tasaisella takapinnalla erillään
takakoloista, kansiupotuksista, kaulalevystä ja takapinnan muotoiluista. Editorissa ohjainta voi raahata ja
Shift-raahauksella kääntää. Ohjain ei saa ulottua 1 mm lähemmäs takareunan
pyöristystä tai reunalistaa, eikä se saa olla takamuotoilun, takakolon
kansiupotuksen tai kaulalevyn päällä.

Valinnainen 9 V:n paristokotelo (`body_battery_box`, oletuksena pois)
jyrsitään takaa samaan `Body_back_controls.nc`-ohjelmaan: 56 × 30 mm kolo
(r 5), 22 mm syvä takapinnasta, ja sen ympärillä 7 mm leveämpi
kansiupotus (70 × 44 mm). Kansi kiinnitetään kahdella ruuvilla kolon
päistä ja leikataan omana `Cover_battery_cavity.nc`-ohjelmanaan. Kotelon
paikka on rungon muodossa (`battery_offset`, `battery_y`,
`battery_angle_degrees`), ja jokaisella pohjalla se on oletuksena niin
lähellä kontrollikoloa (kolojen väli 18–32 mm), jotta
johdon reikä jää lyhyeksi; editorissa kotelon voi raahata. Pariston johdon kanava
ohjainkoloon porataan käsin. `body_battery_count` 2 tekee kotelon
kahdelle paristolle rinnakkain (18 V): kolo on 28 mm leveämpi, 56 × 58 mm
ja kansiupotus 70 × 72 mm. Kahden takakolon kansiupotukset eivät saa
mennä päällekkäin, eikä mikään reikä saa avautua paristokoteloon.
Paristokotelo ja ohjaimet sijoitetaan yhdessä, etteivät ne estä
toisiaan: jos piirretty kotelo estää ohjaimia pääsemästä paikkaan, jossa
ne eivät puhkea yläkoloihin, tai on itse niiden tiellä (kannet
päällekkäin tai pohja ylhäältä jyrsityn ohjainkolon päällä), ohjaimet
saavat paikan, jonka ne saisivat ilman koteloa, ja kotelo siirtyy
vähiten mahdollista niin, että se mahtuu kaiken muun väliin: ensin
lähistöltä 3 mm askelin 15° välein enintään 90 mm ja tarvittaessa
kääntyen enintään 30° (tai 90°), ja jos lähistöltä ei löydy, koko
rungosta 10 mm ruudukolla lähimmästä alkaen. Näin Jackson RR ottaa
Gibson-kolon, Floyd Rosen ja paristokotelon (kotelo siirtyy 3 mm),
superstrat-kolon (kotelo kääntyy 15°) tai aktiivibasson neljä pottia
(kotelo bassosiivelle). Paikallaan mahtuva kotelo pysyy paikallaan, eikä
rungon ulkopuolelle piirrettyä koteloa siirretä.

## Mikit

Mikkikokoonpano valitaan (`body_pickups`): kitaralle HH (oletus), HSH, HSS, H,
SSS tai SS, bassolle PJ (oletus), JJ, P, MM tai RR (kaksi Rickenbacker-tyylistä
bassohumbuckeria, 4003-koko: 90 × 36 mm palikka, kolo 92 × 38 mm, ruuvit
82 mm välein); "custom" ottaa jokaisen
paikan (kaula, keski, talla) tyypin omasta parametristaan. Single coil -kolo
on 20 × 88 mm pyöreäpäinen; keskimikki on oletuksena kaula- ja tallamikin
välisen raon keskellä (`body_middle_pickup_offset` siirtää sen), tallan
single coil on 10° kulmassa diskanttipää tallaa kohti
(`body_bridge_single_coil_angle`), ja piirtoeditorissa
sitä voi raahata kaulan suunnassa. Jokaista mikkiä voi lisäksi kääntää
oman keskipisteensä ympäri (`body_neck_pickup_angle`,
`body_middle_pickup_angle`, `body_bridge_pickup_angle`, enintään 45°
kumpaankin suuntaan, positiivinen kääntää diskanttipään tallaa kohti, single
coil -vinouden ja multiscalen viuhkan päälle): runkoeditorissa
Shift-raahaus kääntää mikkiä, ja kolo, korkeusruuvien upotukset ja
pickguardin aukko kääntyvät mukana. Keskipiste pysyy paikallaan, paitsi
että käännetty tallamikki pitää yhä välyksensä tallaan ja siirtyy tarvittaessa
kaulaa kohti.

Tallamikki on `body_bridge_pickup_offset`:n (21,73 mm) verran mensuurilinjan
edellä, mutta siirtyy itse eteenpäin niin, että sen kolon ja tallan lähimmän
kolon tai sen kohdalla olevan reiän reunan väliin jää
`body_bridge_pickup_clearance` (3 mm) puuta: Floyd Rosen upotus, hardtailin
Ø3 kiinnitysruuvien esiporaukset (10 mm mensuurin edellä; kolo päättyy 14,5
mm mensuurin edelle) ja Tune-o-maticin Ø11,2 tolppareiät (diskanttitolppa 1,6 mm mensuurin
takana; kolo päättyy 7,0 mm sen edelle). Kolo saa ulottua satulalinjan yli
tallaa kohti, mutta mikin keskikohta pysyy aina satulalinjan edellä (siinä
kielet päättyvät); Kahlerin kolo päättyy oletuksena DXF:n mukaisesti 1,2 mm
satulalinjan edelle, ja mikin voi siirtää 3 mm:n päähän Kahlerin levystä
(keskikohta 12 mm satulalinjan edellä). Käsin asetettu suurempi etäisyys
voittaa. Jos siirretty kolo osuisi seuraavaan mikkikoloon (keski-
tai kaulamikin), malli hylkää yhdistelmän `BodyGeometryError`-virheellä.

## Lapa

| Kohta | Speksi |
| --- | --- |
| Muoto | Oma, moderni malli; `headstock_style` valitsee 3+3 (oletus), 6 rivissä bassopuolella tai diskanttipuolella (`6_inline`, `6_inline_reverse`) tai 4+2 / 2+4. Reunat seuraavat viritinreikiä 15 mm:n päässä (`tuner_edge_offset`), mutta rivityyleissä aihioon jää varapuu: 6 rivissä Strat-lobelle vastakkaisella puolella (hartia 71, kärki 62 mm), 4+2:ssa Music Man -muodolle (hartia 76, kärki 45 mm) |
| Pituus | 150 mm; kasvaa automaattisesti, kun viritinrivi tarvitsee (6 rivissä 195 mm) |
| Kulma | 8° (`headstock_angle`, 0–90°). Lapa on aina 16 mm paksu. Satula liimataan sekä otelaudan päähän että kaulaan: kaulassa on satulan kokoinen 5 mm tasainen istukka liimapinnan tasossa (vinolla satulalla tasalevyinen kaistale satulalinjan takana), ja sen takaa kaula laskee 12 mm siirtymällä (`headstock_face_transition`) lavan pintaan ilman porrasta: kallistetulla lavalla pehmeä S-kaari, suoralla lavalla Strat-tyylinen kovera kuppi 4 mm alas. Lavan pinta on aina kohtisuorassa kaulaan nähden ja kallistus alkaa istukan takareunasta; vinolla satulalla vain siirtymä seuraa satulaa. 0° on suora Fender-tyylinen lapa, jonka pinta jyrsitään satulahyllyn takaa 4 mm liimapinnan alle (`headstock_face_drop`), jolloin 16 mm lapa on 20 mm:n alaosassa otelaudan alapinnasta ja kielet saavat kulman virittimille |
| Paksuus | Säädettävä 14–16 mm; oletus 16 mm |
| Hartialeveys | reikien mukaan (3+3: 61,7 mm; 65 mm reunalla, jolla ei ole virittimiä) |
| Kärjen leveys | reikien mukaan (3+3: 42,5 mm; 40 mm reunalla, jolla ei ole virittimiä) |
| Virittimet | 6 × 10 mm läpireikää; rivissä 25,4 mm jaolla 50 mm:stä alkaen; rivityyleissä tapit kielten suorilla linjoilla (kielet eivät taitu satulassa): kuutosrivi kulkee vinosti keskilinjan yli ja sen reuna seuraa tappeja 15 mm:n päässä, 4+2:n pari lavan juuressa rivin kahta ensimmäistä vastapäätä; bassopuoli −Y (`headstock_bass_side`) |
| Reunapuuta viritinreiällä | Vähintään 8 mm |
| Reikäviiste | 45°, 0,2 mm |
| Nimikaiverrus | Valinnainen (`headstock_engraving_text`): teksti kaiverretaan lavan pintaan 1 mm syvään (`headstock_engraving_depth`) V-terällä omassa ohjelmassaan `Headstock_engraving.nc` heti lavan pinnan jyrsinnän jälkeen, pintaa ja sen kulmaa seuraten. Fontti (`headstock_engraving_font`) on yksiviivainen (terä kulkee kirjaimen keskiviivaa): `sans` (oletus, oma yksinkertainen groteski: isot ja pienet kirjaimet, numerot ja vähän välimerkkejä), `script` (Hershey Script, kaunokirjoitus) tai `gothic` (Hershey Gothic English, fraktuura); kahdessa jälkimmäisessä myös ä, ö, å, ü ja é. Isojen kirjainten korkeus `headstock_engraving_height` (6 mm), keskikohta `headstock_engraving_x` / `_y` (oletus 20 mm satulan istukan takana keskilinjalla), suunta `headstock_engraving_angle` (90° = poikittain, luettavissa lapa ylöspäin). Lavan editorissa teksti näkyy sinisenä ja sitä voi raahata. Tekstin on oltava 2 mm irti lavan reunasta, satulan istukasta, viritinrei'istä ja kaularaudan säätökolosta, muuten rakentaminen pysähtyy virheeseen. FreeCAD-mallissa teksti on viivoina lavan pinnalla |

Lavan reunat piirretään (`headstock_outline = "drawn"`, oletus): web-sovelluksen
lavaeditori on auki, siinä raahataan kummankin reunan kahvoja ja kärkeä ja
uusi kahva lisätään klikkaamalla reunaa. Myös lavan päähän voi lisätä
pisteitä klikkaamalla (`headstock_tip_points`): kärki on pyöreä käyrä
kulmasta pisteiden kautta toiseen kulmaan, ja se lähtee kulmista reunan
suuntaan, joten pyöreä pää liittyy sivuihin ilman kulmaa. Ulospäin
raahattu piste tekee pyöreän nokan ja sisäänpäin raahattu loven. Terävä
kärki (Jackson-tyylinen) syntyy, kun reunat kohtaavat: jos kärkikulmat
ovat alle 1 mm (`TIP_POINT_WIDTH`) toisistaan, reunat yhtyvät niiden
puolivälissä yhteen pisteeseen (`pointed`), eikä kärkeen saa silloin
kärkipisteitä. Reunat saavat kapeta alle 1 mm:n vain viimeisellä,
kärkeen asti kapenevalla matkalla; muualla kurouma tai risteäminen on
edelleen virhe. Editorissa kärkikulma tarttuu toiseen 3 mm:n päästä,
terävä kärki liikkuu sen jälkeen yhtenä ja Shift-raahaus erottaa kulmat.
FreeCAD-malli lofataan kärjen lähellä vähintään 12 mm leveäksi ja
leikataan sitten reunojen ja kärjen mukaiseksi. Myös reunat ovat pyöreitä käyriä, jotka saavat kaartua kahvojen
ohi, joten esimerkiksi Stratocaster- tai Schecter-tyylisen lavan voi
piirtää. Kunnes kahvaa siirretään, reunat
seuraavat sovitettua ääriviivaa (myös lavatyylin vaihtuessa), kun virittimien
reiät pysyvät lavatyylin mukaisilla paikoillaan. Jokaisen reiän keskipisteen
on jäätävä vähintään `tuner_edge_offset` (15 mm, bassolla 20 mm) reunasta;
editori näyttää suoja-alueet ja build hylkää liian lähelle tulevan reunan.

Kaulan ja lavan takaliitos on jatkuva, matala ja peukalolle vapaa. Satulahylly
säilyy 5 mm:nä kaikissa lapaliitoksen muutoksissa.

## Kaularauta ja kohdistus

| Kohta | Speksi |
| --- | --- |
| Kaularauta | Kaksitoiminen; kanava 6 mm leveä, 7,5 mm syvä, säätöpäässä porras 7,5 × 10,5 × 14 mm (leveys × syvyys × pituus) ja tasku 9 × 11 × 32 mm |
| Pituus | Kaularaudat myydään kokonaispituuksina 20 mm:n välein (300–600 mm, `truss_rod_stock_lengths`), ja vain ohuin osa pitenee. Oletuksena valitaan pisin kaulaan mahtuva vakiopituus (24-nauhainen 25,5" kitara 440 mm, 7-kielinen 480 mm, basso 600 mm); oman raudan pituus annetaan `truss_rod_rod_length`, ja liian pitkä hylätään suosituksen kera. Säätöpää pysyy paikallaan, lyhyemmän raudan ankkuripää siirtyy. Rauta, ura, pisin mahtuva ja suositus näkyvät build-raportissa ja web-yhteenvedossa |
| Säätö | Valittava (`truss_rod_adjustment`): kannan puoli (oletus) tai lavan puoli |
| Spoke wheel | `truss_rod_spoke_wheel`: auto (oletus: kannassa on, lavassa ei), yes, fretboard_end, between_frets tai no. fretboard_end: pyörä kaulan omassa päässä kolossa, joka jyrsitään otelaudan pään läpi ja kaulaan (pyörä Ø 15 × 6 mm, kolo 17 × 8 mm ja 15,5 mm syvä liimapinnasta, varsi 12 mm raudan kanavasta pyörään Ø 9 mm reiässä); kaula jatkuu viimeisen nauhan yli niin pitkälle, että nauhan ja kolon väliin jää 3 mm puuta (oletuskitarassa 11,3 mm), eikä runkoon tule lovea. between_frets: sama kolo kahden viimeisen nauhan välissä, kaulan pää ehjänä ja kaulan pituus ennallaan (6 mm pyörälle kolo 18 × 7 mm: 0,5 mm tilaa pyörän edessä ja takana, 1,5 mm sivuilla); kummankin nauhauran viereen on jäätävä vähintään 0,7 mm puuta, muuten rakennus pysähtyy virheeseen, eikä viimeisen nauhan kohdalle tule merkkiä. Kanta + wheel: hihnan porattava holkin reikä ja pyörä kannan päädyn takana rungon lovessa. Kanta ilman: kanava jyrsitään kannan päätyyn asti ja säätömutteri on valmiiksi kannan päädyssä, joten reikää eikä rungon lovea tarvita (säätö kaula irti). Lapa + wheel: pyörä avoimessa kolossa satulan takana (`truss_rod_nut_length` + 4 mm, 15,5 mm syvä, ilman kantta); lavan juuren on jätettävä 1 mm puuta alle, joten kulmalavassa (16 mm) pyörä ei käy, suorassa (20 mm) käy, muuten rakennus pysähtyy virheeseen. Lapa ilman: avaimen reikä, josta CNC jyrsii vain lavan päässä avoimen alun: 8 mm (`truss_rod_key_hole_diameter`) levyinen, `truss_rod_nut_length` + 2 mm pitkä lovi akselin syvyyteen (11,5 mm), hyllysatulan kanssa kannen alla, urassa olevan satulan kanssa avoin; jatko porataan tarvittaessa käsin |
| Säätöpää lavassa | Kaularauta on kokonaan kaulan puolella (kanava alkaa satulan istukan takaa). Tavallisen raudan 11 mm tasku ja 10,5 mm porras ovat silloin kaulan ohuessa osassa satulan lähellä (oletuskaulassa 11 mm puuta 1. nauhalla), joten kaula tehdään 1. nauhalta niin paksuksi, että taskun ja portaan alle jää 1 mm (`TRUSS_ROD_MIN_FLOOR`) myös niiden reunoilla, missä D-profiili on jo kaartunut ylös: 17 mm → 18,3 mm (`first_fret_thickness_needed`; paksumpi `first_fret_thickness` säilyy). Sama 1 mm jää jokaisen päältä upotetun raudan kanavan alle: ohut, varsinkin V-mallinen kaula tehdään tarvittaessa paksummaksi |
| Matala kaularauta | `truss_rod_profile` low_profile: matala kaksitoiminen rauta (kuten StewMacin/Hoscon Hot Rod Low-profile: suora 1/4 × 3/8 in kanava liimapinnasta, 4 mm kuusiokoloavain; myös Next Genin Low Pro 6,25 × 9,25 mm sopii samaan). Yksi suora 6,35 × 9,5 mm kanava (`truss_rod_low_profile_width` / `_depth`) ilman porrasta ja taskua; alle jää oletuskaulassa 1,5 mm puuta, joten kaulaa ei tarvitse paksuntaa. Auto ei laita sille spoke wheeliä: kannassa mutteri on kannan päädyssä, lavassa avaimen lovi |
| Säätöholkki | Säädettävät mitat: pyöreä pää Ø 15 × 6 mm rungon puolella, kaulan puolella 12 mm pitkä Ø 9 mm reikä raudan akselilla; akseli 7,5 mm liimapinnasta (mitattu, `truss_rod_axis_depth`) |
| Kannan säätö | Holkin reikä jyrsitään `Neck_top`-ohjelmassa päältä urana (`truss_rod_sleeve_routed`, oletus): 9 mm leveä ura reiän pohjaan asti (akseli + säde = 12 mm) kannan päädyn läpi; reiän yläreuna on 3 mm liimapinnan alla, joten otelauta peittää uran kannan päähän asti (CNC ei poraa vaakasuoraan). Pois päältä reikä jää malliin pyöreänä ja porataan käsin G-coden ohjeen mukaan; rungon kaulataskun päähän lovi holkin päälle, 1 mm välys, 15,5 mm syvä |
| Lavan säätö | Kanava jatkuu satulan alta; mutteri 32 mm urassa lavan pinnassa, uralle kansi levystä omana NC-ohjelmanaan (`Cover_truss_rod`, lavan pinnalle ruuvattuna, ei upotusta) |
| Kaularaudan kansi | `truss_rod_cover_style`: `bell` (Gibsonin kello: leveä pää satulan puolella uran päällä, sivut kaartuvat koveralla kaarella kapeaan kaulaan ja pyöreään kupuun kohti kärkeä; ruuvi leveän pään kummassakin kulmassa uran vierellä ja yksi kuvussa, 41 × 28,5 mm, oletus), `ibanez` (pyöristetty kolmio, 2 ruuvia, 26 × 26), `prs` (pisara, 2 ruuvia, 30 × 22), `rectangle` (pyöristetty suorakaide uran ympärille, 3 ruuvia) tai `custom` (piirretty lapaeditorissa: `truss_rod_cover_points` ja `truss_rod_cover_screws`); `truss_rod_cover_length` / `_width` muuttavat kokoa. Kannen satulan puoleinen pää on 0,5 mm satulan hyllystä. Kannen on peitettävä ura 1 mm:n marginaalilla, ruuvien (3,2 mm) on jäätävä 1 mm puuhun uran ja kannen reunan ulkopuolelle, ja kannen 1 mm lavan reunoista ja viritinrei'istä; muuten virhe kertoo syyn. Kaiverrus pysyy 2 mm kannesta ja sijoittuu oletuksena kannen taakse ensimmäiseen kohtaan kohti kärkeä, jossa se mahtuu viritinreikien väliin (kuten Gibsonin logo kellon takana). Ruuvien esiporaukset (1,5 mm, 8 mm syvä) aloitetaan lavan pinnasta ohjelmassa `Neck_top_small_holes` (laminoidussa kaulassa käsin kannen läpi). Lapaeditorissa kansi piirretään uran päälle: kulmakahvoista sitä muotoillaan vapaasti (custom), reunaa klikkaamalla lisätään kulma, Alt/oikea klikkaus poistaa, pyöreistä kahvoista muutetaan pituutta ja leveyttä; tyylin valinta palauttaa tyylin oman muodon ja koon |
| Satulan istukka | Kannan säädössä satulahylly on tasainen koko satulan leveydeltä (myös monimensuurin vinolla satulalla). Lavan säädössä raudan tasku kulkee satulan alta, joten G-koodin ohje pyytää liimaamaan taskuun raudan päälle puisen täytepalan (esim. 9 × 5 mm) satulahyllyn tasoon ennen satulan liimausta |
| Valinnaiset aukot | Holkin reikä (`truss_rod_sleeve_bore`) ja lavan ura kansineen (`truss_rod_trough`) ovat oletuksena mukana, mutta ne voi jättää pois |
| Vintage-kaularauta takaa | `truss_rod_install` "back" (oletus "top": päältä otelaudan alle): Fenderin vanha tapa. 4,76 mm (3/16 in) rauta kaulan mittaan, kaarevassa kanavassa (`truss_rod_width` 6 mm), joka jyrsitään kaulan takaa ennen selän muotoilua: akseli 4 mm liimapinnasta päissä ja 2,5 mm syvemmällä keskellä (paraabeli), jolloin kiristetty rauta oikenee puuta vasten otelautaa kohti. Kanava alkaa satulan istukan päästä (josta yläpinta laskee lavan pinnalle) ja jatkuu kannan päädyn läpi; säätömutteri kannan päädyssä (kaula irti). Raudan päälle liimataan pähkinälista (skunk stripe) kanavan levyisenä tulpan kapeasta päästä kannan päähän ja ankkurin päälle pähkinäinen pisaratulppa 11 × 30 mm (pyöreä pää ankkurin päällä, kapenee kanavan levyiseksi; pohja tasainen raudan takapinnan syvimmässä kohdassa tulpan alla); ne muotoillaan selän mukana. Vaatii kannan säädön, ei spoke wheeliä (auto ei laita), tavallisen (ei matalaa) raudan, suoran lavan (0°), lavan ja pultatun tai liimatun kaulan; muuten virhe kertoo asetuksen. Ankkurin päälle on jäätävä 1,5 mm puuta ja raudan päälle muotoillun selän alle 3 mm pähkinää koko matkalta, muuten virhe kertoo kohdan (Telecaster-tyylin 17/19 mm kaulassa ohuin 3,1 mm 5. nauhan kohdalla). Päältä ei jyrsitä mitään raudasta; `Neck_back_truss_rod` jyrsii takaa ensin pisaran tulpan pohjaan ja sitten kanavan keskiviivaa pitkin edestakaisin kerroksittain kanavan kaarevaan kattoon asti (20 mm aihiossa 18,4 mm syvä päistä, 15,9 mm keskeltä), ja ohjeet kertovat raudan, listan ja tulpan mitat: liimaa ne, anna kuivua ja höylää aihion selän tasoon ennen `Neck_back_rough`ia. FreeCADissa kanava ja pisara leikataan kaulasta ja pähkinä on omina kappaleinaan (`TrussRodStrip`, `TrussRodPlug`), raudan tila tyhjänä; tasokuvassa ja DXF:ssä (`TRUSS_ROD_WALNUT`) ne katkoviivoin |
| Jyrsintä | Porras ja tasku ajetaan terän säteen (3 mm) verran naapurikolon päälle ja tasku säätöpään suuntaan, jotta pyöreä terä ei jätä kulmiin ulkonemia raudan kanttisille paloille; kanavan ankkuripää jyrsitään sellaisenaan |
| Kohdistus | 2 × 6 mm kohdistustappi kaksipuoliseen koneistukseen |


### Hiilikuituvahvistus

`neck_carbon_rods` upottaa kaulan yläpintaan kaksi hiilikuitutankoa,
yhden kaularaudan kummallekin puolelle, liimattuna otelaudan alle
pinnan tasoon: ne jäykistävät kaulaa taivutusta ja vääntöä vastaan.
Tangon poikkileikkaus valitaan (`neck_carbon_rod_size`): 3,2 × 6,35 mm
(1/8 × 1/4 in, oletus), 4 × 4 mm tai StewMacin 3,2 × 9,5 mm (1/8 × 3/8 in);
"custom" ottaa `neck_carbon_rod_width` × `neck_carbon_rod_depth`. Ura on
0,1 mm tankoa leveämpi epoksille. Tangot alkavat
`neck_carbon_rod_start` (20 mm) satulasta ja jatkuvat
`neck_carbon_rod_length` (tyhjä: kantapään tasaisen osan alkuun, pois
kaulan ruuvien tieltä; oletuskitarassa 387 mm, bassossa 537 mm)
`neck_carbon_rod_offset` keskilinjasta (tyhjä: kaularaudan leveimmän
kohdan vieressä 3 mm puuta välissä, 8,4 mm; lavasta säädettävällä
raudalla 9,15 mm). Uran alle on jäätävä vähintään 2 mm puuta koko
matkalta uran ulkoreunaan asti, ja kaularaudan reittiin ja kaulan
kylkeen 2 mm; StewMacin 1/8 × 3/8 in tangot hylätään oletuskaulassa (alle
jäisi 0,2 mm). `Neck_carbon_rods.nc` jyrsii urat `Neck_top`-ohjelman
jälkeen samalla kiinnityksellä 3 mm terällä (pääterä on uraa leveämpi),
ja sen muistiinpanot kertovat tankojen pituuden. FreeCAD-mallissa urat
leikataan kaulaan ja tangot ovat oma objektinsa (`CarbonRods`);
plan-kuva näyttää ne katkoviivalla otelaudan alla.
## Runko

Runko on aina piirretty (`body_shape`, "Your design"): sen ääriviiva
piirretään web-sovelluksessa raahaamalla spline-ohjauspisteitä, eikä
lomakkeessa ole enää rungon tyypin valintaa. Kitaran oletus on Design by
Jone -pohja (`GUITAR_BODY`, omasta `assets/reference/omarunko.dxf`-piirustuksesta
jäljitetty ja 64 pisteeseen uudelleennäytteistetty ääriviiva), basson
Jazz Bass -henkinen pohja. Pythonissa jäljitetty runko
(`DesignByJoneShape`) on yhä käytettävissä, ja sitä käyttävä tallennettu
design latautuu Design by Jone -pohjana; pohjaksi
voi ladata Design by Jone -rungon, Les Paul-, Stratocaster- tai Jackson
RR -henkisen muodon, ESP LTD Alexi Hexed -henkisen muodon (RR:n ääriviiva;
lataus asettaa myös Hexedin ilmeen: yksi tallahumbucker, yksi
volume-potikka ilman valitsinta, Floyd Rose ja grafiikka porrastettuna
kantena, jonka portaat on piirretty alkuperäisen raitojen kohdalle
kahtena sisäkkäisenä nuolena kaulataskun vierestä siipiin (kaulan
vieressä nuolet kohtaavat rungon reunalla, diskanttisakaran puoli
bassosakaran peilikuvana), kummankin perä terävänä V:nä loven kohdalla: sisempi nuoli mikin ja tallan ympärillä
täydessä korkeudessa, nuolten välinen kaista 1,5 mm alempana (loven
kohdalla vain 4 mm leveä) ja loput reunaan ja siipien kärkiin asti 3 mm
alempana; kaulataskun kohdalla pisteillä ei ole väliä; editori kertoo
vahvistuksessa, mitä se asettaa)
(Les Paul, Stratocaster, Jackson RR, Alexi Hexed ja Jazz Bass ovat
mockuppeja, eivät alkuperäisiä ääriviivoja), Mockingbird-, Telecaster-,
SG-, Explorer- tai Flying V -henkisen muodon (jäljitetty suoraan edestä
otetuista tuotekuvista, mittakaava nauhoista ja viimeinen nauha 4 mm
ennen kaulataskun päätä, mockuppeja; Music Man Axis samoin, mutta
kuvan mukaisena muotoilematta: 404,6 × 319,9 mm, 124 ohjauspistettä
0,3 mm:n sisällä siluetista, kaulan yli suoraan bassosarven ja
diskanttipuolen cutawayn kulmien välillä; pohjassa kytkin bassopuolen
alaosassa, potit tallan vieressä diskanttipuolella ja jakki niitä kohti,
jotta jokainen säädinasettelu mahtuu, kaulapultit vinon kaulataskun
mukaan ja paristokotelo tallan takana; Axis-tyyli asettaa volumen ja
kytkimen rinnakkain alemmalle diskanttipuolelle samaan koloon kuten
kuvassa, jakki koloa kohti; Mockingbirdin pitkä sarvi, nokka
ja bassopuolen lohko sekä Explorerin olka, alakulma ja siiven kärki muotoiltu sen jälkeen käsin; Flying V:n kytkin, siiven suuntaan
käännetty kontrollikolo, jakki ja paristokotelo diskanttisiivellä)
tai Jazz Bass -henkisen
muodon (basson oletus, myös mockup) (oletus Stratocaster); editorissa voi myös raahata kontrollikoloa
(potit mukana), yksittäisiä potteja, kytkinkoloa ja jakkia sekä liu'uttaa
mikkikoloja kaulan suunnassa, kun taas kaulatasku ja talla pysyvät
paikallaan. Kytkinkolon, pottien ja
jakin paikat kuuluvat muotoon; kolojen muodot ovat piirustuksen omia, eivät
likiarvoja. Koordinaatisto on kaulan: X satulasta perään, Y sivulle, yläpinta
Z = 0. Rungon piirteet (ääriviiva, kolot, potikat, jakki) seuraavat kannan
päätä ja tallan piirteet (tallalevyn kolo, tallamikki) mensuuria, joten
mensuurin tai nauhamäärän muutos pitää kaulan taskussaan ja tallan
mensuurilla.

Sääntö: satulasta 12. nauhaan on aina yhtä pitkä matka kuin 12. nauhasta
tallan satuloihin, millä tahansa tallalla, mensuurilla ja satulalla.
Satula (lukkosatulan etupinta) on satulalinjalla X = 0, 12. nauha
mensuurin puolivälissä ja tallan satulat (säätövaran keskellä)
mensuurilinjalla: Floyd Rosen tapit 11,9 mm ennen sitä, Tune-o-maticin
diskanttitolppa kompensaation verran (`compensation`, 1,6 mm = 1/16 in) ja
bassotolppa vielä `bass_setback` (3,2 mm = 1/8 in) sen takana, jolloin talla
kallistuu kielten kompensaation suuntaan ja jokainen satula aloittaa
lyhyen säätövaransa keskeltä. Bassotolppa on bassopuolella: jos
`headstock_bass_side` on +y, talla peilataan. `tests/presets/test_scale_symmetry.py`
varmistaa tämän.

| Kohta | Speksi |
| --- | --- |
| Paksuus | 44 mm laatta; reunat ja viisteet valinnaisia (alla). Paksuuden on oltava äärellinen ja nollaa suurempi (*Body thickness must be greater than zero.*); virhe nimeää paksuuden eikä kaulapulttia, jonka reiän syvyys lasketaan siitä. Paksuuden nimeää myös virhe, kun pulttikaulan runko ei ole kaulataskun syvyyttä (`heel_thickness`, 20 mm) paksumpi, kun runko ei ole takakolojen yläpuolelle jäävää puuta (`body_rear_cavity_top_wall`, 8 mm) paksumpi tai kun läpikaulan tai yksiosaisen soittimen runko on ohuempi kuin kaulan puu 12. nauhalla (13 mm) |
| Kaulatasku | Kaulan oma kapeneva ääriviiva + 0,15 mm välys/puoli, 79,5 mm pitkä, päättyy kannan päähän, 20 mm syvä; avautuu sarvien väliin. Pyöreän kannan (`neck_heel_end` "round") taskun pää seuraa kannan päätä välyksen verran ulompana |
| Kannan pää | `neck_heel_end`: "square" (oletus, Telecaster: suora pää) tai "round" (Stratocaster: 127 mm:n kaari pään poikki, sivuille 6,35 mm:n pyöristykset, joten pää jää kulmissa 8,3 mm lyhyemmäksi kuin keskellä). Stratocaster-kaulapohja valitsee pyöreän, muut pohjat palauttavat suoran. Kaulan ääriviiva, otelaudan pää (kun lauta ulottuu kannan päähän), kaulatasku, kaulan ja otelaudan CAM-ääriviivat, tasokuva ja FreeCAD-malli seuraavat sitä. Kaulapulttien 3 mm päätyseinämä mitataan kannan päähän pultin kohdalla: oletussuorakulmio ja piirretyt pultit siirtyvät tarvittaessa kaulaa kohti (enintään pään lyhenemän verran), ja kaulalevy sijoitetaan niin, että sen kantapään puoleiset pultit jättävät seinämän. Läpikaulassa pyöreää päätä ei ole |
| Kannan kulmat | `heel_corner_radius` (3,5 mm): suoran kannan kaksi kulmaa pyöristetään, koska terä jättää oman säteensä kaulataskun kulmiin (6 mm:n terä 3 mm) eikä teräväkulmainen kanta mene pohjaan. Oletus riittää 6 mm:n ja 1/4 tuuman terälle; taskun kulmat seuraavat kantaa välyksen verran ulompana. Liimattu otelauta jää suoraksi ja peittää kulmat, kaulan puusta tehty otelauta pyöristyy mukana. 0 jättää kulmat teräviksi (silloin `corner_cleanup` siistii taskun). Jos pääterä jättää taskun kulmat kantaa pyöreämmiksi, `Body_top`-ohjelman huomautus kertoo, mitä säätää |
| Kaulan kulma | `neck_angle` (astetta): kaula kallistuu taaksepäin, lapa soittajaa kohti. Taskun pohja on vino: kannan päässä 20 mm syvä, suussa `body_neck_pocket_length` × tan(kulma) syvempi (2°: 22,8 mm), ja se jyrsitään 0,1 mm portaina (`FLOOR_TERRACE_STEP`) taskun jälkeen; portaat jäävät enintään 0,1 mm vinon pohjan yläpuolelle, ja kaula lepää niiden reunoilla. Kaula kääntyy taskun pohjan kannanpuoleisen pään ympäri, ja talla siirtyy niin, että mensuuri (ja 12. nauha puolivälissä) pitää kielen kallistettua linjaa pitkin nauhojen yläpinnan tasolla (2°, 24": talla 1,04 mm satulaa kohti). Tyhjä: 2° Tune-o-maticin kanssa (`NECK_ANGLE_TUNE_O_MATIC`; tasakantisella rungolla 2–2,5° on tavallinen, Les Paulin kaareva kansi 3–5°), muuten 0°. Enintään 6° |
| Mikkikolot | DXF:n humbucker-kolo korvakkeineen, 41 × 85,9 mm, 22 mm syvä; keskipisteet x = 491,7 ja 587,9 |
| Säätöruuvien syvennykset | Ø 6 mm, 8 mm kolon pohjan alle, ±39,95 mm keskilinjasta |
| Talla | Vaihdettava (`body_bridge`): oletus Kahler 7300 (ruuvattava, levyn kolo 55 × 65 × 25 mm); vaihtoehdot Floyd Rose Original valmistajan jyrsintäpiirustuksen mukaan (tapit Ø10 k/k 73,91, 11,9 mm skaalaviivan edellä; 95,25 mm leveä upotus, joka kapenee 71,12 mm:iin 42,44 mm:n kohdalla (pituus 79,38), jyrsitään kokonaan 6,73 mm syväksi ja syvennetään 11,18 mm:iin etummaisen 15,88 mm tappihyllyn takaa porrastaskuna sen sisällä; pohjassa 20,96 × 82,85 × 29,59 block-kolo, joka avautuu jousikoloon; takana jousikolo 123,19 × 56,64 × 16,13 + 28,19 mm syvä block-tasku ja 2 mm kansiura 8 mm kolon ulkopuolelle, johon tulee kuuden ruuvin levystä leikattava kansi omana `Cover_floyd_rose_spring_cavity.nc`-ohjelmanaan (piirustus on 44,45 mm rungolle; paksummassa rungossa jousikolo ja block-tasku syvenevät erotuksen verran, jotta block-kolo avautuu aina läpi); upotus 3,56 mm leveämpi vipupuolella), Tune-o-matic + stop bar (4 × Ø11,2 reikää) ja hardtail (6 string-through + 5 esiporausta). Floyd Rose -mitat valmistajan piirustuksesta, muut lähtöarvoja — tarkista laitteesta |
| Potikkakolo | DXF:n manteli tallan takana, takaa 36 mm (8 mm puuta kanteen), kansiura 2 mm |
| Kytkinkolo | DXF:n ympyrä Ø 44 yläsakaran juuressa, takaa 36 mm, kansiura Ø 59,5 × 2 mm |
| Akselireiät | Kytkin Ø 12,7; potikat 2 × Ø 10 kohdissa (642, 86) ja (682, 87) |
| Johdinkanavat | `body_wire_channels` (oletus päällä): jokainen mikkiura ja takakolojen erillinen kytkinkolo johdotetaan ohjainkoloon lähimmän jo johdotetun kolon kautta (ohjainkolo, aiemmin johdotettu mikkiura tai kytkinkolo), joten rivissä olevat mikit ketjuuntuvat kuten Stratissa ja Les Paulissa ja Les Paulin vipukytkin liittyy kaulamikin kautta; paristokotelon johto suoraan ohjainkoloon (`Battery wire hole`, jolloin `Body_back_controls`-ohjelman vanha käsiporausmuistiinpano jää pois); tallan maadoitus ohjainkolosta tremolon jousikoloon (jousipidin), muuten lähimpään tallan uraan tai reikään. Ei ohjaimia (`none`), ei johdotusta. Pickguardin alla kanava jyrsitään päältä (10 mm leveä, enintään 16 mm syvä, ei uria syvempi) `Body_top`-ohjelmassa; kanavan uran ulkopuolinen osa on oltava pickguardin alla eikä sen aukoissa (aukko saa ylittää uran 1 mm), 2 mm muista koloista. Muualla suora käsin porattava reikä pitkällä terällä (Ø 6, maadoitus Ø 3): terä tulee kolon avoimesta pinnasta (uran päältä, takakolon takaa) sen kauemman reunan ohi, reikä alkaa kolon seinästä ja päättyy toisen kolon seinään. Korkeus ja kulma haetaan niin, että reikä aukeaa molempiin koloihin seinän kautta, jättää 3 mm puuta pinnan alle (veistetty tai porrastettu kansi ja käsinoja huomioiden) ja takapinnan yläpuolelle (vatsaleikkaus huomioiden), 2 mm muihin koloihin ja reikiin (myös jakkiporaus), pysyy rungossa 2 mm reunasta, on enintään 60° jyrkkä ja terän matka reunalta enintään 300 mm. Sopivista valitaan se, joka on lähimpänä mikkiuran pohjaa (johdot kulkevat siellä), sitten loivin. Reiät mallinnetaan FreeCADiin, piirretään plan-kuvaan punaisella katkoviivalla ja `Body_top`-muistiinpanoissa on porausohje (mistä kolosta mihin, kummalta pinnalta, kulma, alku korkeuksineen, suunta ja pituus). Jos suoraa reikää ei löydy, muistiinpano jättää sen rakentajalle. Runkoeditori ei laske johdotusta (vain build). Neck-through-rungon osissa ovat niihin ulottuvat kanavat; reiät porataan liimattuun runkoon |
| Säätimet kuten alkuperäisessä | Fender-, Gibson- ja Jackson-tyylit sijoittavat säätimet, jakin ja mikit kuten alkuperäisessä (mitattu suoraan edestä otetuista kuvista, joiden rungon ääriviiva on sovitettu pohjan ääriviivaan 2–5 mm:n tarkkuudella, ja käyttäjän Strat-piirroksesta stratbody.dxf). Telecaster: '52:n säädinlevy (`TELE_PLATE`: 155 × 32 mm upotus, 142 × 25,4 mm kolo 24 mm potikoille, levyn keskeltä kytkinaukko −50 mm, volume −2, tone +57, ruuvit ±74,5) 92,5 mm diskanttipuolella, takapää 1,2° keskiviivaa kohti, kuppijakki kylkeen tone-potikan kohdalle vinosti koloon, kaulamikki 31,4 mm kannasta, tallamikki 28,6 mm satulalinjan edessä 16° vinossa, ei spoke wheeliä (vintage). Stratocaster: vintage SSS -suojalevy jäljitetty kuvasta, säätimet levyssä kuten alkuperäisessä (`pickguard_controls`: kytkin 42,8° vinossa volumen edessä ja ulompana, tone-potikat portaittain alareunaa kohti) piirroksen omassa säädinkolossa (`pickguard_cavity_points`, kärki katkaistu 2,5 mm tallamikin urasta), jakkikolo vinossa levyssään 67,5 mm reunasta (`jack_inset`) ja poraus suoraan säädinkoloon, mikit piirroksen urissa (24,7 / 83,8 mm kannasta, tallamikki 36,9 mm satulalinjan edessä 10°). Les Paul: neljä potikkaa porrastettuna kuten '59-reissuessa (`rear_pots`), kolo ja kansi niiden ympärille, jakki kylkeen niiden taakse; SG: potikat matalalla diskanttipuolella kuten '61:ssä, kytkin sarvessa tallan tasolla samassa kolossa niiden kanssa (yksi kolo ja kansi kaikelle), jakki kanteen (`body_jack` "top"); Explorer: kytkin yläsarvessa, kolme potikkaa rivissä alemman siiven reunan suuntaisesti, jakki alareunasta; Jackson Rhoads: kolme potikkaa diskanttisiivessä ja kytkin niiden välissä samassa kolossa, jakki siiven sisäreunasta. Gibson-tyylien tallamikki 39,6 mm satulalinjan edessä |
| Piirretyt säätimet | Rungon muodon `rear_pots` sijoittaa generoidun takakolon potikat (`gibson_4`, `rear_3`, `rear_2`, `volume_1`, `active_4` saman potikkamäärän kanssa) piirrettyyn paikkaan; kolo on niiden ympärille 13 mm:n ympyröiden kupera verho (kannesta tulevalle jakille 12 mm) ja kansi 6 mm ulompana; kytkin, jonka oma kansi osuisi niiden koloon, on samassa kolossa 13 mm:n ympyrässä, ja `switch_in_control_cavity` vie kytkimen samaan koloon kaukaakin (SG: yksi kolo kaikelle elektroniikalle). Kannen ruuvi on jokaisen kulman (verhoa rajaavan ympyrän) vieressä reunuksen puolivälissä kuten Gibsonin kannessa, ja sen alle jää koloon pieni puulevike: kolon ääriviiva kiertää 5 mm:n ympyrän ruuvin ympäri (`COVER_SCREW_TAB`), 2 mm koloon päin. Ruuvi on niin lähellä kulman kaaren keskikohtaa kuin levike pysyy irti osista (huone miinus 1 mm, `ROOM_PLAY`), eli kyljellä potikan vieressä; alle 25 mm:n päässä jo sijoitetusta ruuvista oleva kulma jää ilman (`COVER_SCREW_SPACING`), ja alle kolme kulmaa (yksi potikka) jakaa ruuvit tasaisesti ilman levikkeitä. Les Paul saa neljä ruuvia, yhden kunkin potikan viereen, SG viisi. Tasokuva ja runkoeditori piirtävät kansien ruuvit yhtenäisellä viivalla. `pickguard_controls` (kytkin ja kolme potikkaa), `pickguard_switch_degrees` ja `pickguard_cavity_points` piirtävät Strat-säätimet ja niiden kolon; piirrettyjä ei siirretä suojalevyn alle. Editorin säädinryhmän raahaus siirtää nekin |
| Jakki | Ø 12,5 poraus alkaa siitä, missä muodon jakkilinja (oletus 742, 107,5 suuntaan 202,5°) kohtaa rungon ääriviivan, millä tahansa rungolla, ja jatkuu 3 mm ohjainkolon seinän yli (muuten 55 mm; `body_jack_depth` kiinnittää pituuden). `body_jack`: side (kylkilevy tai putkijakki), cup (Tele-kuppi tai Electrosocket: 7/8" eli 22,2 mm upotus 25 mm syvä reunassa), strat (Strat-tyylinen kansilevy päällä: Ø 25,4 × 32 mm kolo ylhäältä 4 mm reunasta, poraus jatkuu siitä ohjainkoloon) tai plate (Jazz Bass -levyssä, vain `jazz_bass`-asettelun kanssa: ei porausta) tai top (kanteen kuten SG:ssä: Ø 9,6 mm reikä muodon `jack_offset` / `jack_y`-kohtaan läpi takakoloon, vain takakoloasettelun kanssa; piirretyt `rear_pots` tekevät kolon sen ympäri, muuten kolon on oltava sen alla). `jack_inset` siirtää strat-jakin kolon niin kauas reunasta jakkilinjaa pitkin, ja jos poraus ei siitä osu ohjainkoloon, se johdetaan suoraan kolon lähimpään kohtaan. Runkoeditori varoittaa, jos poraus ei osu ohjainkoloon |

## Reunat ja viisteet

Kaikki valinnaisia ja oletuksena pois: reunojen pyöristys päältä ja takaa
(`body_top_edge_radius`, `body_back_edge_radius`), pyöristyksen sijaan
reunanauhan ura (`body_*_binding_width` / `_depth`, syvyys oletuksena 6 mm),
soittokäden viiste päälle bassopuolen takakaaren kohdalle
(`body_arm_contour_*`, oletuksena 60 mm leveä ja 240 mm pitkä) ja mahaviiste
taakse bassopuolen yläkaaren kohdalle (`body_belly_cut_*`, 70 × 260 mm)
sekä reisiviiste taakse diskanttipuolen vyötärölle, johon runko nojaa
reiden päällä istuen soitettaessa (`body_leg_contour_*`, 45 × 180 mm,
syvin vyötärön sisimmässä kohdassa 40–260 mm kantapään takana).
Viisteet kapenevat reunaa pitkin molempiin päihin. Viiste ei koskaan
ulotu sarveen: jos se ulottuisi sivun sarven tyven eteen (kohta, jossa
reuna lähtee kaulalta: takimmainen kantapään edessä oleva sivun piste,
joka on alle puolet sivun uloimmasta), sitä siirretään reunaa pitkin
taaksepäin, kunnes se alkaa tyvestä. Stratin bassopuoli kapenee sarven
tyvestä vyötärölle, joten mahaviiste kulki ennen sarven kärkeen; nyt se
kulkee tyvestä vyötärön ohi (Strat-tyylissä 190 mm pitkä). Soittokäden viisteen
alkuviivan voi piirtää runkoeditorissa (`arm_contour_points`): vihreä
viiva pyöreine kahvoineen, päät rungon reunalla; viiste ulottuu reunasta
viivaan asti ja on syvin siellä, missä viiva on kauimpana reunasta.
*Auto arm contour* palauttaa automaattisen. Mahaviisteen alkuviivan voi
piirtää samalla tavalla (`belly_cut_points`, sininen viiva, katsottuna
päältä kuten ääriviiva), kun `body_belly_cut_depth` on päällä; *Auto belly
cut* palauttaa automaattisen. Reisiviisteen viiva piirretään samoin
(`leg_contour_points`, sinivihreä viiva, *Auto leg contour*). Kantapään muotoilu (`body_heel_relief`)
tehdään taakse kohtaan, jossa kaula liittyy runkoon, jotta käsi ylettyy
ylimmille nauhoille: loivennus (`"contour"`) on sileä viiste, joka on
rungon kaulanpuoleisella reunalla `body_heel_relief_depth` (6 mm) syvä ja
nousee pintaan viivalla; lovi (`"notch"`) on yhtä syvä tasainen porras,
jonka seinämä on viivalla. Viivan voi piirtää runkoeditorissa
(`heel_relief_points`, luumunvärinen viiva kahvoineen); muuten se on
U-muoto kantapään ympäri `body_heel_relief_reach` (15 mm) kantapään pään
takaa ja yhtä kauas kaulataskun sivuilta, kummankin pään ollessa siellä,
missä viiva ensin lähtee rungosta. *Auto heel relief* palauttaa
automaattisen. Muotoilu ulottuu kantapään ohi vain diskanttipuolelle,
jossa käsi kiertää kantapään ympäri ylimmille nauhoille: viivasta
(piirretystä tai automaattisesta) säilyy sen viimeinen osa kaulan
suuntaisen rajan diskanttipuolella, ja siitä, missä se ylittää rajan,
viiva jatkuu rajaa pitkin rungon kaulanpuoleiseen reunaan, joten
muotoilu päättyy rajaan (loivennus ohenee siinä olemattomiin, lovessa
ja viisteessä on seinämä). Loivennuksen syvyys rungon reunalla myös
nousee pehmeästi nollasta täyteen 10 mm:n matkalla reunan kummastakin
päästä (`HEEL_RELIEF_FADE`), joten siellä, missä viiva kohtaa reunan
(taskun bassoseinän kohdalla, kaarteessa), muotoilu loppuu loivasti
eikä täyden syvyyden suorana kulmana. Viisteessä ilman kaulalevyä myös
sivut viettävät: viivalta pinta laskee suoraan viisteen syvyyteen
15 mm:n matkalla (`HEEL_BEVEL_SIDE_RUN`), joten kaulan suuntaisilla
sivuilla (taskun bassoseinä, diskanttipuoli) on kalteva viiste eikä
pystysuoraa pudotusta; kaulalevyn alla viiste pysyy tasaisena viivaan
asti, jotta levy istuu sillä. Kantapään ympäri, taskun mukaan ja
piirrettynä raja on kaulataskun bassoseinä: muotoilu kattaa koko
kantapään eli kaulataskun kohdan takapinnalla eikä enempää
bassopuolelta. Diskanttikulman poikki raja on keskilinja. Viisteellä
kallistettu kaulalevy vie viisteen 2 mm levyn bassoreunan ohi, jotta
levy istuu kokonaan viisteellä; levy kallistuu kaulan suuntaan tai
diskanttikulmaa kohti, ei koskaan bassopuolelle. Kokonaan rajan
bassopuolelle piirretty viiva hylätään. Muotoilu on viivoitettu pinta reunan ja viivan välillä,
joten sarvien välinen kovera reuna leikkautuu siististi. Kaulapulttien
hylsyt upotetaan `body_neck_ferrule_depth` muotoilun pintaan, ja
taskun yläpuolelle on jäätävä vähintään 5 mm puuta; liian syvä muotoilu
nimeää pultin. Läpikaula- ja yksipalarungossa kantapäätä ei ole.
Hylsyjen sijaan kaulapultit voi kiristää kaulalevyä vasten
(`body_neck_plate`): `"plate"` on Fender-tyylinen neljän pultin levy
(`body_neck_plate_length` 63,5 × `body_neck_plate_width` 50,8 mm, reiät
`body_neck_plate_hole_inset` 6,35 mm reunoista, eli 50,8 × 38,1 mm
välein, kulmat pyöristetty reikien ympäri) ja `"asymmetric"` sama levy,
jonka diskanttipuolen kaulanpuoleinen kulma on viistetty
`body_neck_plate_clip` (19 mm) kummaltakin reunalta kuten Fenderin
muotoillussa kantapäässä; sen kulman pultti siirtyy lävistäjää pitkin
sisemmäs. Levy keskitetään kaulan poikki ja sen kantapään puoleiset
reiät tulevat niin lähelle kantapään päätä kuin `body_neck_bolt_end_wall`
sallii; levy määrää pulttien paikat, joten runkomuodon `neck_bolts` ja
`body_neck_bolts_outward` eivät niitä siirrä. Levyä ei jyrsitä, mutta se
piirretään tasokuvaan, DXF:n `NECK_PLATE`-tasolle ja runkoeditoriin, ja
sen on oltava kokonaan tasaisella takapinnalla: 1 mm takareunan
pyöristyksen tai reunanauhan sisäpuolella, irti takapinnan muotoiluista
ja takakansista. Kantapään muotoilun automaattinen viiva valitaan
kentällä `body_heel_relief_line`: `"around"` (oletus) on U kantapään
ympäri, `"pocket"` kaulataskun ääriviiva
`body_heel_relief_reach` ulompana joka puolelta (kulmat pyöristettyinä)
taskun sivuja pitkin ja sen pään ympäri; kumpikin kattaa koko kantapään
taskun bassoseinään asti (runkoeditori piirtää
automaattisen viivan täsmälleen leikattavana viivana, ei käyränä
kahvojen kautta; kahvat ovat tasavälein viivalla), `"corner"` kantapään
diskanttipuolen kulma, jonka
45 asteen suora viiva rajaa: viiva leikkaa keskilinjan
`body_heel_relief_reach` rungon kaulanpuoleisen reunan takana, ja levyn
vieressä se kulkee tarvittaessa kauempana, 2 mm levyn kulman ohi.
Kulmaviisteessä tasainen pinta viettää kulman poikki; kaulalevyn kanssa
levy kallistuu Ibanezin tapaan kulmaa kohti (ks. viiste alla).
Levyn valinta ei itse vaihda viivaa: levyn päälle osuva muotoilu
piirretään sellaisenaan ja hylätään vasta rakennettaessa. Jos kulmaviiva
jää rungon ulkopuolelle (levyn kulman takana ei ole runkoa),
runkoeditori piirtää sillä välin U:n ja kertoo syyn punaisella, ja
rakennus hylkää sen. Viiste (`"bevel"`) on kaulan suuntaan viettävä
tasainen pinta diskanttipuolella: se on täysisyvä siellä, missä keskilinja lähtee rungosta kaulan
puolella, ja nousee pintaan viivansa kauimmassa kohdassa kantapään
takana; muualla viivalla on seinämä kuten lovessa. Hylsyt upotetaan
siihen kuten loivennukseen. Kaulalevy voi istua viisteellä kallistettuna
(Ibanezin Tilt Joint; Ibanezin AANJ on ohennettu, pyöristetty kantapää
upotetuin hylsyin, eli loivennus): levyn pultit menevät kohtisuoraan
viistettä vastaan ja kallistuvat kantapään päätä kohti, joten levy
sijoitetaan niin, että kantapään puoleiset pultit tulevat taskuun
`body_neck_bolt_end_wall` ennen kantapään päätä, ja levyn on oltava
kokonaan viisteen kaltevalla osalla. Corner-linjalla levy kallistuu
diskanttipuolen kulmaa kohti (Ibanezin tapaan): viiste rajataan U:lla
kantapään ympäri, jotta levy mahtuu sille, mutta se viettää kulmaa
kohti, ja pultit kallistuvat kantapään päätä ja bassopuolta kohti
mennessään sisään. Levy siirretään sen verran diskanttipuolelle, että
pultit tulevat taskuun keskilinjan molemmin puolin, ja kaulan reunan
seinämä mitataan siellä. CNC poraa viisteeseen vain
keskityspisteet (1 mm syviä), ja `Body_back_small_holes`-ohjelman
muistiinpanot kertovat, miten reiät porataan käsin viisteen kulmassa
(kiila porapöydälle); vinot reiät mallinnetaan FreeCADiin.
Viisteet ja pyöristykset
ajetaan ball nose -terällä omissa ohjelmissaan (`Body_top_edges.nc`,
`Body_back_edges.nc`), reunanauhan ura pääterällä ääriviivan jälkeen.
FreeCAD-mallissa ne ovat 1 mm porrastuksina.

Kehäviisteet päälle ja taakse koko rungon ympäri kuten SG:ssä ja
Mockingbirdissä (`body_top_bevel_width`, `body_back_bevel_width`,
`body_bevel_angle` 25°): vakiokulmainen viiste, joka on reunalla
leveys × tan(kulma) syvä, jätetään suoraksi kaulan kohdalta ja
häivytetään 20 mm:n matkalla: päällä kaulataskun vierestä (5 mm kaulan
leveimmän puolikkaan ulkopuolelle kantapään edessä), takana samoin
pulttikaulan levyn ja läpikaulan vierestä (läpikaulan vieressä runko on
kaulan omaa aihiota, jonka kanta jo laskeutuu takapintaan), mutta
liimatulla kaulalla vain siitä, missä kaula lähtee rungosta (rungon
etureuna), joten takaviiste kiertää kantapään ympäri, ja jos takapinnalla
on pyöristetty jakso, josta viiste alkaa ja johon se päättyy, ei sielläkään
(SG:n kantapää viistetään myös rungon etureunan yli). FreeCAD-malli
porrastaa viisteen jokaisella syvyydellä erillisinä alueina kustakin
yhtenäisestä osasta (`ContourCut.level_regions`): yksi alue raon yli
(sarven kärjessä, jossa viiste ohenee olemattomiin, tai kanttiin jätetyn
jakson yli) leikkasi uran. Rungon muodon
`top_round_points` / `back_round_points` merkitsevät pareittain reunan
jaksot, jotka viiste jättää reunan pyöristykselle (kunkin parin pisteiden
välillä lyhyempää tietä); viiste loivenee kunkin jakson molemmin puolin
60 mm:n matkalla (`AROUND_ROUND_FADE`), joten se yhtyy pyöristykseen eikä
lopu kuin seinään. Runkoeditori piirtää jaksot ääriviivaa pitkin (yläpinnan
oranssina, takapinnan violettina katkoviivana hieman sisempänä) ja niiden
päihin neliökahvat, jotka liukuvat reunaa pitkin (kahvat hieman reunan
sisäpuolella, irti ääriviivan omista kahvoista); *Round top edge* /
*Round back edge* lisää jakson häntään, Alt- tai oikea klikkaus poistaa
sen. SG-pohjassa häntä on pyöristetty alakaarten leveimmästä kohdasta
alkaen ja takana lisäksi ohjauskotelon puoleinen alakaari diskanttipuolen
vyötäröltä (häntä pyöristetty, Les Paul -foorumi ja kuvat);
Mockingbird-pohjassa kaulanpuoleinen pääty (sarvet ja cutawayt) ja häntä
päällä ja takana, sivut viistettyinä. Viiste kapenee sarven kärjessä
enintään 45 %:iin rungon leveydestä siinä kohdassa ja väistää 2 mm:n
päästä saman pinnan kolot, kannet, pleksin ja reiät (ja loppuu, missä
kolo aukeaa kylkeen, kuten SG:n kaulatasku); jokainen kavennus loivenee
reunaa pitkin enintään 1 mm 4 mm:n matkalla (`AROUND_TAPER`), joten
väistö on vyötärö eikä lovi. SG-tyylissä 18 mm päällä ja 14 mm takana
25°:ssa, Mockingbird-tyylissä 12 mm molemmissa 30°:ssa, kummassakin
5 mm:n pyöristys reunoissa. Piirretty pleksi (SG:n) on tasaisella
kannella: yläviisteen päälle osuvat pisteet siirretään viisteen
sisäpuolelle 2 mm:n päähän siitä (`ContourCut.clear_of`), joten viiste
jatkuu cutawayta pitkin pleksin vieressä. SG-tyylin humbuckerit ovat
rengaskehyksissä, joihin pieni pleksi liittyy.

## Epoksikaukalo

`body_epoxy_tray_depth` (0 = ei) jyrsii kanteen koko rungon kokoisen
matalan kaukalon epoksivalua varten: reunaan jää `body_epoxy_tray_rim`
(4 mm) puuta, ja jokaisen kannen aukon (kaulatasku, mikkikolot, tallan ja
elektroniikan kolot, jakkikolo, kaularaudan säätökolo, johdotuskanavat ja
kaikki kannesta poratut reiät) ympärille jää yhtä paksu seinä, joten
epoksia ympäröi kaikkialla yhtä leveä puu eikä epoksi valu aukkoihin.
Vanhan designin oma `body_epoxy_tray_wall` jätetään pois latauksessa. Epoksi kaadetaan
kaukaloon pinnan tasoon ja hiotaan tasaiseksi. Kaukalo vaatii tasaisen
kannen (ei kaarevaa tai porrastettua kantta, käsinojaviistettä tai
läpikaulaa), reunuksen on oltava leveämpi kuin kannen reunan pyöristys tai
reunanauhan ura, ja takakolojen päälle on jäätävä vähintään 3 mm puuta.
`Body_top` jyrsii kaukalon ensimmäisenä päätyöterällä seinien ympäri
(tasku jättää saarekkeet pystyyn), ja kolot jyrsitään sen jälkeen seinien
sisään. Kaukalon kohtaa, joka on kapeampi kuin terä (kahden seinän tai
seinän ja reunuksen välissä; oletuskitarassa kaulataskun ja kaulamikin
seinien väli on 2 mm), ei jyrsitä, vaan se jää puuksi. FreeCAD-malli
leikkaa kaukalon samoin vain sieltä, mihin päätyöterä ulottuu
(`tray_tool_radius`, build antaa terän säteen). FreeCAD mallintaa sen, tasokuva piirtää sen meripihkana, DXF
`EPOXY_TRAY`-tasolle, ja runkoeditori näyttää sen.

## Kaareva kansi

Valinnainen (`body_carved_top`, mikä tahansa runkomalli; valinta ja syvyys `body_carve_depth` myös runkoeditorin vieressä): kansi kaarretaan
Les Paul -tyylisesti. Kansi pysyy täydessä paksuudessa tasaisella
keskialueella, jonka raja (mistä lasku lähtee) piirretään suorilla ja
kaarilla: osien ympärysympyröiden kupera verho — kaulatasku ja
kaularaudan säätölovi 3 mm, jokainen mikki 12 mm (`PICKUP_RING_REACH`,
jotta mikin kehys, humbuckerin noin 92 × 45 mm, lepää kokonaan
tasaisella), talla (kolot, levy, tolppa- ja nastareiät) 15 mm
(`body_carve_margin`). Sivut ovat suoria ja kapenevat kaulaa kohti, kulmat
kaaria ja takapää puoliympyrä. Pinta laskee pehmeästi (smoothstep)
`body_carve_depth` (9,5 mm) alemmas ja tasaantuu reunalla
`body_carve_rim` (8 mm) levyiseksi suoraksi kaistaksi; missä tasainen on
lähempänä reunaa kuin reunakaista + 25 mm (`CARVE_MIN_FALL`), reunakaista
kapenee, jotta laskulle jää tilaa. Reunalle jää aina vähintään 1 mm
reunakaistaa (reunanauhan tai -pyöristyksen kanssa sen leveys + 1 mm),
myös kaulataskun suulla, joten reunanauhan ura on aina reunakaistan
tasolla. Tasainen alue pysyy vähintään 12 mm (`PLATEAU_EDGE_FALL`) irti
tuosta kaistasta, joten missä se kulkee reunaa pitkin (Les Paulin
leikkaus kaulataskun vieressä, jossa kannelle jäi muutama mm pudota koko
korkeutensa eli seinämä), laskulle jää tilaa; kaulataskun suulla kansi
laskee taskun seinien vierestä (pohja ei muutu, ja kaula jää reunalla
kaaren yläpuolelle kuten Les Paulissa). Vain mikkien kehykset
(`PICKUP_RING_KEEP`, 7 mm reiän ympäri: humbuckerin kehys ulottuu noin
5 mm reiän yli, tasaisen alueen 12 mm marginaali on väljä) ja tallan osat
(`keep`) pysyvät tasaisella lähempänäkin; 12 mm leveänä Les Paulin
leikkauksen kohdalla kaulamikin kehysalue jätti kannelle 5 mm pudota koko
korkeutensa, seinämän reunanauhan viereen. Lasku lasketaan tarkoilla etäisyysmuunnoksilla ja tasoitetaan
(harmoninen relaksointi): pinta vain laskee tasaiselta reunalle päin,
ilman taitteita tai kupruja. Oletukset Les Paulin mukaan: 5/8"
vaahterakansi ja 1/4" reunanauha jättävät 3/8" kuvun, runko 2 1/4"
keskeltä ja 2" reunalta (`body_thickness` 50,8 sellaiselle).

Takakolot pysyvät 8 mm (`body_rear_cavity_top_wall`) kaarevan pinnan
alla: ne madaltuvat sen verran kuin pinta laskee niiden kohdalla, ja alle
3 mm seinämä hylätään. Kyynärviiste ei käy kaarevan kannen kanssa.
Reunan pyöristys ja reunanauhan ura jyrsitään reunakaistan tasolta, ja
kaiverrus seuraa kaarta. `Body_top_carve.nc` ajetaan heti tappien jälkeen:
tasapäinen terä (`carve_tool_diameter`, 0 = pääterä) rouhii kaaren
kerroksittain, viimeinen kerros pintaa seuraten, ja rivien portaat
hiotaan käsin, kuten käsin portaittain jyrsitty kansi. Kunkin kerroksen
pätkät ajetaan lähin ensin, ja lyhyt siirtymä (enintään neljä riviä)
syötetään leikkauksessa eikä turvakorkeudella, joten terä ei enää hyppää
tasaisen alueen yli joka rivillä. Reunakaistan taso jatkuu rungon reunan
yli vain terän säteen + 3 mm (`CARVE_EDGE_REACH`) 12 mm kaistan sisällä
(tapit pysyvät kaistan ulkopuolella). Les Paul 6 mm pääterällä noin
92 min (aiemmin kuulapääviimeistelyineen 315 min), 10 mm rouhintaterällä
noin 55 min ja 12 mm noin 47 min. `carve_finish` viimeistelee lisäksi
rouhintaterän levyisellä pallojyrsimellä 1 mm välein (sileä mutta hidas). FreeCAD-mallissa kansi
leikataan kuutiollisen B-spline-pinnan alle, jonka ohjauspisteinä ovat
korkeudet 4 mm välein (jyrkässä laskussa Les Paulin leikkauksen kohdalla
nostettu pinta jäi 6 mm välillä jopa 2 mm liian korkealle, 4 mm välillä
0,7 mm ja 3 mm välillä 0,34 mm; kannen leikkaus kestää 6, 9 ja 14 s;
terävöitynä ja naapuripisteiden rajoissa; makroon
kirjoitetaan vain korkeudet ruudukkona): sileä ja
kevyt, eikä se aaltoile jyrkissä kohdissa tasaisen alle. Missä tasainen
on lähellä reunaa (Les Paulin kaulamikki leikkauksen kohdalla), kansi
putoaa koko syvyytensä muutamassa millissä, jyrkemmin kuin kuutiollinen
pinta taipuu, ja malli notkahti mikin kehyksen kulman alle; siksi
ohjauspisteitä nostetaan (`_carve_held_up`), kunnes pinta on jokaisessa
ohjauspisteessä ja niiden neljännesväleissä kaarteen tasolla tai sen
yläpuolella: malli ei koskaan leikkaa kantta syvemmältä, vain jyrkässä
laskussa hieman matalammalta (muutama mm alle 1 %:lla laskusta).
Reunakaista, joka pidetään reunan tasolla koko rungon ympäri
(`edge_rim`, reunanauhan tai -pyöristyksen leveys + 1 mm), leikataan
ensin omalla nopealla tasoleikkauksellaan reunan tasoon, joten nostettu
pinta ei jätä puuta reunanauhan päälle kaulataskun vieressä. Tasaisen alueen
kohdalla pinta on 0,3 mm (`CARVE_PLATEAU_LIFT`) kannen yläpuolella:
smoothstep-lasku alkaa vaakasuorana, joten aivan kannen yläpuolella oleva
pinta kohtasi kannen lähes tangentiaalisesti, ja silloin leikkaus
epäonnistui äänettömästi (runko jäi leikkaamatta tai jopa kasvoi).
Nosto jättää mallissa laskun ensimmäiset 0,3 mm (G-code jyrsii ne). Kansi
leikataan viimeisenä, kolojen ja reunojen jälkeen (ne leikkautuvat
tasaiseen aihioon paljon nopeammin), ja tulos tarkistetaan: jos leikkaus
silti epäonnistuu, makro kokeilee 0,001 ja 0,01 mm toleranssia ja
hyväksyy ensimmäisen kelvollisen tuloksen, joka poisti noin kaarteen
verran puuta (`CARVE_REMOVED`, ±30 %); muuten se pysähtyy virheeseen.
Kannen mallintamista portaina (kuin käsin eri kokoisilla sabluunoilla)
kokeiltiin: se on FreeCADissa moninkertaisesti hitaampi, koska jokaisen
portaan seinä on satoja tahkoja. Plan-kuva ja runkoeditori näyttävät tasaisen alueen rajan
katkoviivana.

## Koristekaiverrus

Valinnainen (`body_engraving`, oletuksena pois): kanteen kaiverretaan
Design by Jonen pintakuvion (`pintakuviodesignbyjone.dxf`) tyylinen
kiehkurakuvio. Kuvion aihio on viisi kaarta (laaja kiehkura, siitä
kiertyvä kierre ja pieni kärki, koukku ja pitkä kaari); aihion kopiot
arvotaan kannelle siemenluvusta (`body_engraving_seed`, sama siemen
antaa aina saman kuvion; runkoeditorin *New pattern* arpoo uuden)
noin `body_engraving_spacing` (50 mm) välein, kukin käännettynä
piirustuksen jompaankumpaan suuntaan. Kaaret rajataan 10 mm rungon
reunan sisäpuolelle ja 4 mm irti koloista, mikeistä, tallasta ja sen
levystä, pleksistä, viisteistä ja rei'istä. Takapuolen koloja ei
väistetä (niiden päälle jää 8 mm puuta), ellei kaiverruksen alle jäisi
alle 3 mm. Arvonnassa ei
tule liian tiheitä rykelmiä (enintään 10 viivaa 30 × 30 mm:n alueella)
eikä yksittäisiä viivoja: yksinäinen viiva tai alle 40 mm:n irrallinen
viivaryhmä jätetään pois. Kaiverrus on
2 mm syvä (`body_engraving_depth`) ja ajetaan omana ohjelmanaan
`Body_top_engraving.nc` V-terällä (`engraving_tool_angle` 60°, ura
2,31 mm leveä, 1 mm kerroksin). FreeCAD-mallissa se näkyy viivoina
kannen pinnalla (ei uria).

Kuvion voi vaihtaa (`body_engraving_pattern`, myös runkoeditorin vieressä);
kaikki arvotaan samasta siemenestä, `body_engraving_spacing` asettaa
mittakaavan, ja kaikki rajataan samalle alueelle (alle 8 mm:n pätkät
jätetään pois):

| Kuvio | Kuvaus |
| --- | --- |
| `scroll` (oletus) | Design by Jonen kiehkurat, yllä |
| `evh_stripes` | Eddie Van Halenin Frankenstrat-tyyliset teippiraidat: suoria 6–16 mm leveitä nauhoja ristiin (kuuteen suuntaan ±12°), yksi kaksinkertaista spacingin neliötä kohden; kummankin reunan viiva kaiverretaan, ja myöhempi raita peittää aiemmat kuin teippi |
| `flame` | Liekkivaahteran tapaiset aaltoviivat rungon poikki, noin spacing/5 (vähintään 6 mm) välein, vierekkäiset lähes samassa vaiheessa, joten ne eivät leikkaa |
| `ripples` | Ryhmiä sisäkkäisiä renkaita (2–6 kpl, 8 mm välein), myöhempi ryhmä peittää aiemmat |
| `crackle` | Satunnainen solukuvio (Voronoi) kuin säröillyt lakka, solu noin spacingin kokoinen |
| `camo` | Woodland-maastokuvio reliefinä, ei viivoina: suljettuja lohkoisia muotoja (viisi harmonista lohkoa) 1–3 ulos työntyvällä sakaralla (0,35–0,8 × koko, kapenevat), leveys 0,3–0,55 × spacing (vähintään 12 mm), venytetty enintään 2,3-kertaiseksi kuvion suuntaan (yksi suunta siementä kohden, muoto ±25°). Jokainen saa yhden neljästä tasosta, `body_engraving_depth` / 4 välein (oletuksena 0,5, 1, 1,5 ja 2 mm), satunnaisesti, tai syvemmän kuin muoto, jonka päälle sen keskipiste osuu. Muotoja tavoitellaan 2,5 spacingin neliötä kohden, kunnes 600 peräkkäistä yritystä ei tuota yhtään. Saman tason muodot pysyvät 3 mm erillään (eivät sulaudu); eri tasojen muodot saavat mennä päällekkäin, jolloin syvempi näkyy (kuten jyrsinnässä, kun kukin tasku jyrsitään omaan syvyyteensä), kunhan jokaisesta jää näkyviin vähintään puolet ääriviivasta; toisistaan erillään olevat pysyvät 3 mm erillään, ettei väliin jää ohutta seinämää. Jos muoto ei mahdu, sitä kokeillaan ensin vähemmillä sakaroilla, sitten 0,75-kertaisena pienempänä ja pyöreämpänä; pienimmätkin ovat vähintään 12 mm leveitä ja lohkoisia. Toisen sisältä aloitettu muoto muotoillaan sen mukaan (0,4–0,6 × koko, enintään yksi sakara; neljännes yrityksistä aloitetaan tarkoituksella ison muodon sisältä), ja kokonaan matalamman sisällä oleva jyrsitään sen pohjasta. Muoto vain tasaisen pinnan päälle: veistetyllä kannella sen tasanteelle, porrastetulla yhden portaan sisälle, taso mitattuna portaan pinnasta. `Body_top_relief.nc` jyrsii muodot tasapäisellä jyrsimellä (`relief_tool_diameter`, 3 mm) `engraving_step_down`-askelin; FreeCAD leikkaa ne taso kerrallaan, runkoeditori varjostaa ne sitä tummemmiksi mitä syvempiä, syvemmät päällimmäisinä |
| `pinstripe` | Yksi raita rungon ympäri 0,5 mm marginaalin sisäpuolella, reunaa myötäillen kuin maalattu pinstripe (Jackson RR, ESP LTD Alexi Hexed); katkeaa kolojen, tallan, pleksin ja muotoilujen kohdalla sekä siellä, missä sakara kapenee alle kaksinkertaisen marginaalin. Siemen ja spacing eivät vaikuta; etäisyys reunasta on `body_engraving_margin` ja leveys syntyy syvyydestä (`body_engraving_depth`, V-terän ura noin 1,15 × syvyys) |
| `drawn` | Toisessa ohjelmassa piirretyt viivat: runkoeditorin *Export SVG* -pohjan *Pattern*-tasolla on nykyinen kuvio, ja *Import SVG* lukee tason viivat `body_engraving_lines`-kenttään (X kantapään päästä, kuten piirretty, ohennettuna 0,05 mm:n tarkkuuteen), jos niitä muutettiin; kaikki viivat poistettuina kaiverrus kytkeytyy pois. Viivat otetaan millin välein ja rajataan kuten muutkin kuviot; suljettu viiva pysyy suljettuna, alle 3 mm:n palat jätetään pois. Vasenkätisessä peilattuna; ilman viivoja build kertoo syyn |

Porrastettu kansi (`body_stepped_top`, myös runkoeditorin vieressä)
laskee kantta kaistoittain reunan suuntaisesti, kuten ESP LTD Alexi
Hexedin grafiikassa. Jokaisella portaalla on raja; sisimmän rajan sisällä
kansi on täydessä korkeudessa ja jokainen reunempana oleva kaista
`body_top_step_height` (1,5 mm) alempana kuin sen sisäpuolinen. Rajat
piirretään (muodon `step_points`: kullekin portaalle suljettu pisteviiva,
suorat viivat pisteiden välillä, uloin ensin, kukin edellisen sisällä
leikkaamatta sitä, paitsi rungon ulkopuolella, kaulataskussa tai alle
3 mm:n päässä reunasta, jossa viivat saavat kohdata) tai ne ovat
ääriviiva sisennettynä kunkin
`body_top_step_insets`-arvon verran (oletus 12 ja 40 mm). Runkoeditori
piirtää rajat violetteina vinoneliökahvoin: kahvaa raahaamalla, viivaa
klikkaamalla (uusi piste) tai Alt-klikkaamalla (pisteen poisto) rajat
tallentuvat piirretyiksi, ja *Auto steps* palauttaa sisennykset.
Rajat kulkevat siipiä ja sakaroita pitkin niin pitkälle kuin ne ovat
leveitä; kapeammat sakarat jäävät kokonaan alempaan kaistaan. Mikkien ja
tallan on oltava sisimmän rajan sisällä (muuten build hylätään; editori
piirtää portaat silti), takakolojen kansiseinämä säilyy laskettujen
kaistojen alla, eikä porrastettu kansi käy yhteen kaarevan kannen,
käsinojan viisteen tai pleksin kanssa. Reunapyöristys ja reunalista
jyrsitään uloimmalle kaistalle ja kaiverrus seuraa tasoja.
`Body_top_steps.nc` ajetaan heti ohjaustappien jälkeen: ensin sisimmän
portaan kaista yhden portaan syvyyteen, sitten seuraava syvemmälle,
kierroksina reunan suuntaisesti; kunkin kaistan viimeinen kierros jyrsii
portaan seinämän tarkasti. FreeCAD-malli leikkaa portaat renkaina.

## Omat suunnitelmat

Lomakkeen jokainen kenttä kertoo merkityksensä, kun hiiren vie sen nimen
päälle (nimi on alleviivattu katkoviivalla): selitys otetaan koodin omasta
dokumentaatiosta (luokkien `Args:`-kuvaukset ja parametrien yläpuolen
kommentit), ja heti näkyville perusasetuksille on kirjoitettu selkokieliset
selitykset (`field_help.FIELD_HELP`).

Web-sovelluksen **Save design** tallentaa kaikki asetukset, myös soittimen,
kitaran nimen, piirretyn rungon ja lavan reunat, JSON-tiedostoksi omalle
koneelle; kun kitaralla on nimi (*Guitar name*, soittimen valinnan alla),
tiedosto nimetään sen mukaan. **Save as…** (Ctrl/Cmd+Shift+S) tallentaa
suunnitelman toisella nimellä, jonka myös kitara saa: Chrome ja Edge
kysyvät nimen ja kansion omassa ikkunassaan, muissa selaimissa sivu kysyy
nimen ja tiedosto latautuu kuten *Save design*. Rakennuksen jälkeen **Download all NC files
(.zip)** lataa kaikki NC-ohjelmat yhtenä ZIP-tiedostona kitaran nimellä
(`<Guitar name>.zip`): sen sisällä kitaran niminen kansio, siinä kansio
osaa kohden ja ohjelmat numeroituina ajojärjestykseen
(`Neck/02_Neck_top.nc`) sekä `README.txt`, jossa ohjelmat työkaluineen ja
aika-arvioineen.

Rakennuksen tulos näkyy heti valmistuttuaan ensimmäisenä: leveällä
näytöllä oikean sarakkeen ylälaidassa, kapealla (≤ 900 px) suoraan
build-painikkeiden ja soittimen valinnan alla, editorien yläpuolella.
Ensin yhteenveto (aihiot, ohjelmat aika-arvioineen), sitten lataukset,
tasokuva ja työradat; virhe näkyy samassa kohdassa. Jos kohta ei ole
näkyvissä, kun tulos tai virhe tulee, sivu vierittää sen esiin.
Kapealla näytöllä tiedostotaulukko mahtuu ruutuun: tiedoston linkit
(*Download*, *Plot*, *Simulate*) rivittyvät allekkain ja nimi katkeaa
alaviivan kohdalta, ja liian leveä taulukko vierii omana laatikkonaan
(tulososio leikkaa ruudun yli menevän pois, joten *Simulate* jäi
näkymättömiin).

*Build 3D and CNC files* -painike on omalla, sarakkeen levyisellä
rivillään; *Reset*, *Undo* ja *Redo* ovat sen alla.

Editorien painikerivit mahtuvat yhdelle riville: SVG- ja DXF-pohjien
vienti ja tuonti ovat *File ▾* -valikossa, runkoeditorin *Auto*-painikkeet
näkyvät vain ominaisuuden ollessa päällä (pleksi, kyynärvarren muotoilu,
porrastettu kansi, vatsan muotoilu) ja *New pattern* vain satunnaisen
(ei piirretyn) kaiverruksen kanssa. Leveällä näytöllä lomakesarake pysyy
näkyvissä, kun piirrokset ja tulokset vierivät, joten editorien omat
*Undo*/*Redo* näkyvät vain kapealla näytöllä.

Lomakkeen yläpuolella on hakukenttä *Find a setting…*: se näyttää vain
kentät, joiden nimessä tai selityksessä on jokainen kirjoitettu sana
(alaviivat luetaan väleinä), myös editorien ruutuihin siirretyt, ja avaa
niiden ryhmät ja taitot; tyhjennettynä taitot palaavat ennalleen.

Lomakkeen kentät on nimetty sanoin (*Pickup frame direction*, ei
`body_pickup_frame_direction`; rungon kentistä etuliite `body_` pois).
Kentän koodinimi (jota tallennetut suunnitelmat ja ohjeet käyttävät)
näkyy hover-tekstin lopussa, ja haku löytää kummallakin.

Rakennuksen tulos on lyhyempi: lataukset ovat osittain taitettuina
(suljettuina, otsikossa ohjelmien määrä), ohjelman työratakuva on *Plot*-
linkki sen rivillä eikä oma rivinsä, ja yhteenvedossa ohjelmat ovat
yhdellä rivillä (määrä ja arvioitu kokonaisaika) ja kunkin työkalu ja
aika taiton alla. Aihiolle, jolla ei ole kohdistustappeja, ei mainita
tappien paikkoja.

Haun alla oleva valinta *Show only the settings changed from their
defaults* näyttää vain oletuksesta muutetut asetukset (myös editorien
ruutujen), päivittyen kun arvoa muutetaan tai se palautetaan; jos mitään
ei ole muutettu, lomake kertoo sen.

Editorin tilarivillä tuonnin huomautus on omalla rivillään (seuraavaan
muutokseen asti) ja sen alla piirroksen tila; ongelma (mikä ei mahdu)
näkyy lihavoituna punaisena.

Suunnitelma säilyy selaimessa: jokainen muutos (ja kitaran nimi)
tallentuu sinne, ja sivu palauttaa sen uudelleen ladattaessa (tilarivi
kertoo sen, jos se ei ole oletukset); *Reset* aloittaa alusta. Jokaisella
välilehdellä on oma suunnitelmansa, jota muut välilehdet eivät muuta:
toisen välilehden rinnalle avattu alkaa uudesta suunnitelmasta (tilarivi
kertoo sen), ja selaimen *Monista välilehti* antaa kopion. Kun muita
välilehtiä ei ole auki, sivu palauttaa viimeksi muutetun tai katsotun
välilehden suunnitelman; muut kannattaa tallentaa ennen sulkemista
(*Save design*).

Uusi versio tulee voimaan tavallisella sivun latauksella: sivu hakee
manifestin (`wheel.json`) joka kerta omalla osoitteellaan selaimen ja
CDN:n välimuistin ohi, ja `app.js` ja wheel haetaan sen build-tunnuksella.
`tools/build_site.py` leimaa sivuun (`index.html`) sen oman tiivisteen ja
kirjoittaa saman manifestiin; sivu, jonka leima ei ole manifestin, on
vanha kopio välimuistista ja latautuu kerran uudelleen omalla
osoitteellaan (`?page=…`), jota mikään välimuisti ei sisällä.
Paikallisesti `tools/serve_site.py` palvelee sivuston `Cache-Control:
no-cache` -otsakkeella (selain tarkistaa jokaisen tiedoston joka kerta),
ja Apachelle (MAMP) `site/.htaccess` tekee saman sivulle, skriptille ja
manifestille.

Ctrl/Cmd+Enter käynnistää rakennuksen mistä kohtaa sivua tahansa (myös
kenttää kirjoitettaessa). Kun varsinainen *Build*-painike on vieritetty
näkyvistä (kapealla näytöllä sivu, leveällä lomakesarake), oikeaan
alakulmaan tulee kelluva *Build*, joka näyttää rakennuksen aikana
*Building…* kuten varsinainenkin.

Valitun kentän selitys näkyy sen alla (lomakkeessa ja editorien
*Settings*-kohdissa) niin kauan kuin kenttä on valittuna: myös
kosketusnäytöllä, jossa hover-tekstiä ei ole.

Työratakuvat valitaan osittain ryhmitellystä listasta (ohjelmat
vaiheittain, oletuksena rungon yläpuoli), ja nuolilla voi selata
seuraavaan ja edelliseen.

Editorissa raahattaessa osoittimen vieressä näkyy mitta: rungon kahvan tai
osan siirtymä kaulan suuntaan ja poikki (*+20.2 mm along · −10.1 mm
across*, mikrofonilla vain kaulan suuntaan), käännön kulma ja venytyksen
muutos; lavan reunakahvan etäisyys satulasta ja keskiviivasta sekä
viritinreiän etäisyys satulasta ja reunasta. Painettu kahva (rungon
ääriviivan kahva, lavan reunakahva tai viritinreikä) valitaan ja
korostetaan: nuolinäppäimet siirtävät sitä näytön suuntiin 0,5 mm (Shift
5 mm), myös pystyyn käännetyssä tai peilatussa piirroksessa, ja kukin
siirto tallentuu kuten raahaus (nopeat siirrot yhtenä Undo-askeleena) ja
näyttää mitan hetken. Viritinreikä liukuu kaulan suunnassa reunaa
mukaillen ja poikittain lähemmäs reunaa tai siitä pois. Esc tai painallus
taustaan poistaa valinnan. Myös rungon osan (mikrofoni, ohjauskolo,
jakki, paristokotelo) voi valita painamalla ja siirtää nuolilla kuten
pudottamalla; mikrofoni liikkuu vain kaulan suuntaan, ja ohjauskolo vie
potentiometrit mukanaan.

Editorien piirroksia voi zoomata: Ctrl/Cmd+rulla tai trackpadin nipistys
zoomaa osoittimen kohdalta (enintään 20-kertaiseksi); zoomattuna taustaa
raahaamalla piirros siirtyy, ja tuplaklikkaus taustaan tai kulman
zoomauspainike (*2.7× · Fit*, myös tuloksen kuvissa) näyttää koko
piirroksen. Kosketusnäytöllä kaksi sormea taustalla zoomaa nipistämällä
sormien keskikohdan ympäri ja siirtää kuvaa sormien mukana (tuloksen
kuvissa yksi sormi vierittää sivua kuten ennen). Piirroksen kulmapainikkeet ovat omalla kaistallaan
piirroksen yläpuolella, joten ne eivät peitä sen yläreunaa (työratakuvan
otsikkoa). *Full window* näyttää
piirroksen koko selainikkunan kokoisena kahvoineen; editorin tilarivi
näkyy silloin alareunassa (päivittyen samalla tavalla) ja *Undo*- ja
*Redo*-painikkeet *Close*-painikkeen vieressä (*Close* tai Esc
palauttaa sivun). Piirroksen toisen
yläkulman *Measure* tuo mittatikun näkyvän alueen keskelle (myös
tuloksen kuviin, jotka ovat millimetreinä): päitä raahataan, ja ne
napsahtavat 8 px:n päässä olevan kahvan tai reiän keskelle (Alt ei
napsauta, Shift pitää tikun vaaka- tai pystysuorana); viivasta vetämällä
koko tikku siirtyy. Pituus ja vaaka- ja pystysuuntainen osuus näkyvät
tikun keskellä (*30.1 mm · ↔ 30.0 · ↕ 3.0*), ja tikku pysyy piirroksen
päällä uudelleenpiirroissa, kunnes *Measure* poistaa sen. Zoom säilyy uudelleenpiirrossa, tavallinen rulla vierittää
sivua, ja kaikki kahvat toimivat kuten ennen.

Varianttikenttien (piirretty runko, talla) oletuksina pidetään soittimen
omaa varianttia (Design by Jone -rungon ääriviiva ja sijoittelut, 5-kielisen
basson hardtail), joten ladattu tai palautettu suunnitelma ei näytä niitä
muutettuina, kun ne ovat soittimen omat.

Kun suunnitelmaa muutetaan rakennuksen jälkeen, tuloksen yläpuolelle
tulee huomautus, etteivät tiedostot enää ole suunnitelman omat, ja
*Build again* -painike; kun suunnitelma on taas sama kuin rakennettaessa
(esim. Undo), huomautus poistuu.

Tuloksen *Print*-painike (tai selaimen oma tulostus, kun tulos on)
tulostaa työpajaan sopivan sivun: kitaran nimi, soitin ja päivä
otsikkona, yhteenveto, kaikki ohjelmat auki ja tasokuva sekä huomautus,
jos suunnitelma on muuttunut rakennuksen jälkeen; lomake, editorit,
lataukset ja työratakuvat jätetään pois.

Avoimen ryhmän otsikko pysyy näkyvissä yläreunassa, kun sen kenttiä
vieritetään (leveällä näytöllä lomakkeen oman sarakkeen yläreunassa).

Lomakkeen ryhmien otsikot kertovat, montako ryhmän asetusta on muutettu
oletuksesta (*Body · 3 changed*, editorien ruutujen asetukset mukaan
luettuina), ja *Show only the settings changed from their defaults*
-valinnan perässä on muutettujen asetusten kokonaismäärä. Ryhmän yläreunassa
on muutosten ollessa *Reset 3 to defaults* -painike, joka kysymisen jälkeen
palauttaa ryhmän muutetut asetukset oletuksiin (variantin tyyppi ensin,
sen omat kentät sen mukana) yhtenä Undo-askeleena.

Oikean sarakkeen yläreunassa on vieritettäessä näkyvissä pysyvä
pikalinkkipalkki: *Result* (kun tulos on), *Body*, *Headstock*, *Inlays*
(kun editori näkyy) ja kapealla näytöllä *Settings*, koska lomake on
silloin sivun lopussa.

Tuloksen tasokuvaa ja työratakuvia voi zoomata samoin kuin editorien
piirroksia: Ctrl/Cmd+rulla tai nipistys, raahaus siirtää ja tuplaklikkaus
näyttää koko kuvan.

Esc sulkee avoimen *File ▾* -valikon, ja näppäimistön kohdistus palaa
valikon otsikkoon.

Kun valittu kenttä on muutettu oletuksesta, sen selityksen alla näkyy
oletusarvo (*Default: 44*) ja *Reset to default* -painike, joka palauttaa
oletuksen (myös editorien *Settings*-kohdissa; Undo kumoaa palautuksen).

Selaimen välilehden otsikko on kitaran nimi; rakennuksen ajan sen
edessä on *Building…*, ja jos rakennus päättyy toisen välilehden ollessa
edessä, otsikko kertoo tuloksen (*✓ Built* tai *✗ Build failed*), kunnes
sivu on taas näkyvissä.

Otsikkorivin *Shortcuts*-painike (tai `?`-näppäin muualla kuin kentässä)
avaa listan sivun pikanäppäimistä ja hiiren liikkeistä; editorien omat
kahvatoiminnot ovat niiden *How to edit* -ohjeissa.

Otsikkorivin *Tour*-painike (ja ensimmäisellä käynnillä itsestään) käy
peruspolun läpi viidessä vaiheessa: soitin ja nimi, runko, lapa (kun sillä
on editori), asetukset ja Build. Kukin vaihe korostaa osansa ja himmentää
muun sivun, ja kortissa on *Next* ja *Skip tour* (myös Esc). Runko- ja
lapavaiheessa osoitin näyttää, mitä tehdä: se vetää satunnaisen kahvan
ulos ja takaisin tai liu'uttaa mikrofonia kaulan suuntaan ja takaisin.
Liike vain piirretään ja palautetaan täsmälleen, joten suunnitelma ja
Undo-historia eivät muutu, ja käyttäjän oma painallus piirroksessa
pysäyttää sen ensin. Viimeinen vaihe pyytää painamaan Buildia, ja
rakennus päättää kierroksen.

Haku korostaa löydetyt sanat kenttien nimissä.
`/`-näppäin muualla kuin kentässä vie hakukenttään. Hakukentässä
*Find a setting…* Enter vie ensimmäiseen löytyneeseen
asetukseen (arvo valittuna, valmiina kirjoitettavaksi yli) ja Esc
tyhjentää haun.

Lomakkeen käsin avatut ryhmät muistetaan selaimessa: uudelleenlataus,
soittimen vaihto tai ladattu suunnitelma avaa samat ryhmät (haun avaamia
ei muisteta); ilman muistettua tilaa auki ovat *Body* ja *Machining*.

Hiiren rulla valitun numerokentän päällä vierittää sivua (tai saraketta)
eikä muuta kentän arvoa, jota selain muuten askeltaisi huomaamatta.
Numerokentän nuolinäppäimet askeltavat 1, Shiftin kanssa 10 ja
Alt/Optionin kanssa 0,1 (kokonaislukukenttä 1).

Arvo, jota ei voi lukea (ei luku, rikkinäinen JSON), merkitään
punaiseksi heti kun se annetaan (Enter tai kentästä poistuminen), ei
kesken kirjoittamisen, ja syy näkyy kentän selitteessä; merkintä
poistuu heti kun arvo on taas luettava. Editorin kopiokenttä välittää
lomakkeelle vain luettavan arvon, ja rakennuksen virheviesti nimeää
kentän (*Thickness (body_thickness): Needs a number*); viestin *Go to
Thickness* -painike avaa kentän ryhmän (tai editorin *Settings*-kohdan,
kun kenttä on siellä) ja valitsee kentän.

Runkoeditorin *Turn upright* näyttää piirroksen pystyssä, kaula ylöspäin
(neljännes myötäpäivään; *Turn sideways* palauttaa vaakanäkymän, joka on
oletus). Se on pelkkä näkymä: koordinaatit ja kaikki raahaukset toimivat
kuten ennen, valinta muistetaan selaimessa, ja lapa- ja inlay-editori
pysyvät vaakatasossa.

Kaiverruskuvion satunnaissiemenen (`body_engraving_seed`) vieressä on
*Reroll*-painike sekä lomakkeessa että runkoeditorin *Settings*-kohdassa:
se arpoo uuden siemenen, ja kuvio piirtyy uudelleen (kuten *New
pattern*, joka lisäksi kytkee kaiverruksen päälle).

Editorien pitkät ohjetekstit on supistettu otsikoiden *How to edit the
design*, *How to edit the headstock* ja *How to edit the inlays* alle, ja
ne aukeavat vasta otsikkoa klikkaamalla.

Jokainen asetus, joka muuttaa editorin kuvaa, on kuvan yläpuolella
editorin omassa ruudussa otsikon *Settings (N)* alla, oletuksena
supistettuna (otsikossa lukee *· changed*, kun jokin niistä on muutettu;
lomakkeen rivi piilossa sillä aikaa):
runkoeditorissa kaulan liitos, mikkien asettelu, kunkin aseman mikki ja
paikka sekä viuhkan seuraaminen, talla ja sen viuhkan seuraaminen,
kontrollit, valitsin, jakki, pleksi, humbuckerin kehykset, kyynärvarren
ja vatsan muotoilut, kaareva ja porrastettu kansi, kaiverrus, akkukotelo
ja kaulapulttien suunta (leveällä, vähintään 1200 px näytöllä kahdessa
sarakkeessa); lapaeditorissa virittimien asettelu ja bassopuoli, lavan
pituus, viritinreiät, satulan tyyli ja lukkosatula, kaiverrusteksti sekä
kaularaudan säätö, kehrä ja kansi; inlay-editorissa merkkien tyyli,
nauhat, koot, syvyys ja reunamarginaali sekä otelaudan reunanauha. Koko
soittimen asetukset, jotka muuttavat kaikkia kuvia (mensuuri,
kielimäärä, kätisyys, satulan leveys), jäävät lomakkeen alkuun, ja
hienosäätömitat *Advanced*-taittoon.
*Save design* -painikkeessa on merkki (*Save design •*), kun suunnitelma
eroaa samassa välilehdessä viimeksi tallennetusta tai ladatusta
(muistetaan myös uudelleenlatauksen yli); jos mitään ei ole vielä tallennettu tai ladattu,
merkki tulee, kun jotain asetusta on muutettu tai kitara nimetty.
*Recent ▾* -valikko *Load design* -painikkeen vieressä luettelee kuusi
viimeksi tässä selaimessa tallennettua tai ladattua suunnitelmaa uusin
ensin tiedostonimen mukaan (uudelleen tallennettu vie vanhan paikkansa);
valittu ladataan kuten sen tiedosto, ja muutettujen asetusten korvaamisesta
kysytään ensin.
Ctrl/Cmd+S tallentaa suunnitelman kuten *Save design* ja Ctrl/Cmd+O avaa
tiedostovalitsimen kuten *Load design* (selaimen oman sivun tallennuksen ja
avauksen sijaan). Suunnitelmatiedoston (.json) voi myös pudottaa
sivulle: raahattaessa yläreunan palkki kertoo, mitä pudotus tekee, ja
muu pudotettu tiedosto torjutaan (selain ei avaa sitä sivun tilalle).
Editorin piirrokseen pudotettu SVG tai DXF tuodaan sen ääriviivaksi
(inlay-editorissa merkiksi) kuten *Import* tekee; raahattaessa piirros
kehystetään ja palkki kertoo, mihin tiedosto tuodaan.
**Load design** lataa tiedoston takaisin lomakkeeseen ja editoreihin. Tiedostovalitsin
aukeaa heti napista (Safari ei avaa sitä vahvistusdialogin jälkeen), ja
kysymys muutettujen arvojen korvaamisesta tulee vasta, kun tiedosto on
valittu. Asetukset,
joita käytössä oleva versio ei tunne, ohitetaan ja luetellaan. Vanhemman
version arvot päivitetään ensin (`webapp.upgrade_design`): ennen
lapaeditoria tallennettu `headstock_outline` "fitted" ilman piirrettyjä
reunoja latautuu "drawn"-muodossa, joka on sama sovitettu ääriviiva, joten
lapaeditori asetuksineen on auki kuten uudessa suunnitelmassa. Kun editorin
ruutu on piilossa (headless-kaula tai sovitettu lapa piirretyin reunoin),
sen ruudun asetukset (`headstock_style`, `nut_style`, kaiverrus) näkyvät
lomakkeessa. Mitään ei tallenneta palvelimelle.
**Undo** ja **Redo** (Resetin vieressä ja jokaisen editorin ruudussa, tai
Ctrl/Cmd+Z ja Ctrl/Cmd+Shift+Z / Ctrl+Y) kumoavat ja palauttavat
suunnitelman muutoksia: editorin raahaus (kun se päättyy), pohja tai
poisto, lomakkeen kentän muutos, Reset, soittimen vaihto ja ladattu
suunnitelma ovat kukin yksi askel, enintään 100 askelta. Historia on koko
sivulle yhteinen; napin vihje kertoo lomakkeen nimillä, mitä kenttiä askel
muuttaa (*Undo: Thickness*, *Undo: Bridge · Baseplate length*), ja uusi
muutos tyhjentää palautettavat askeleet. Tekstikentässä näppäimet kumoavat
selaimen tapaan kirjoitusta.
Tallennettu suunnitelma rakennetaan paikallisesti komennolla
`python -m cncguitarwizard build-prototype001 --design oma.json --output
build/oma`: G-koodit, DXF:t sekä FCStd- ja STEP-mallit, joita selain ei
pysty tekemään. Tiedosto luetaan kuten web-sovellus sen lataa
(`webapp.load_design`): vanhan version arvot päivitetään, puuttuva arvo on
soittimen oletus ja tuntematon asetus ohitetaan ja luetellaan.

## CNC

| Kohta | Speksi |
| --- | --- |
| Kone / ohjain | TwoTrees H40 / GRBL; G-koodin murre valittavissa (`post_processor`): GRBL (oletus), LinuxCNC, Mach3/4 / UCCNC, Marlin, Fanuc-tyyppinen teollisuusohjain tai KOSY / nccad (`.knc`-tiedostot, syöttö nccad:n yksiköissä mm/min ÷ 6, kara releellä 6), ja karan kiihdytysodotus (`spindle_dwell`, sekunteina, kirjoitetaan kunkin murteen yksiköissä) |
| Koneen liikealue | `machine_x_travel` (leveys) ja `machine_y_travel` (pituus), mm; tyhjänä ei rajaa. Jokainen osa ajetaan oletuksena sivuttain eli X-suunnassa; jos osan ohjelmat eivät mahdu niin mutta mahtuvat Y-suuntaan, kaikki ne käännetään neljänneskierros vastapäivään nollapisteen ympäri (osan X koneen Y:ksi, Y koneen −X:ksi, tapit mukana), ja aihio käännetään pöydällä samoin. Esim. 750 × 1000 mm koneella 650 mm kaula-aihio ajetaan sivuttain ja 850 mm bassokaula Y-suunnassa. Mittana on terän kulkema matka kaikissa osan ohjelmissa nollapiste ja tapit mukaan lukien. Käännetyn ohjelman muistiinpanot alkavat käännöstä; jos osa ei mahdu kumminkaan päin, se jää sivuttain ja muistiinpanot kertovat tarvittavan liikealueen. Raportissa `machine_turned`, `machine_span_mm` ja `fits_machine` |
| Yhdistetyt ohjelmat | Valinnainen (`combine_programs`, oletuksena pois): peräkkäiset ohjelmat, jotka ajetaan samalla terällä, samassa kiinnityksessä (`Setup.fixture`) ja samalla nollapisteellä, kirjoitetaan yhdeksi ohjelmaksi, esim. `Body_back` + `Body_back_controls` → `Body_back_and_controls`; kappaleen kääntö tai käsin tehtävä työvaihe välissä (tapit paikalleen, upotusten liimaus) aloittaa aina uuden ohjelman |
| Yleisterä | 6 mm päätyjyrsin, enintään 3 mm Z-askel |
| Nauhauraterä | 0,6 mm, vain nauhauriin, enintään 1 mm Z-askel |
| Viimeistelyvara | 0,30 mm |
| Työjärjestys | Kalibrointilevy → testipalikka → Prototype001 |
| Rungon G-koodi | `Body_index_pins.nc` → `Body_top.nc` → käännä keskilinjan ympäri tapeille → `Body_back.nc` |
| Nollapiste | X/Y kohdistustappi 1, Z aihion yläpinta kummassakin asetuksessa; jokainen ohjelma alkaa ja päättyy tapin päällä |
| Kohdistustapit | 2 × Ø6 (`index_pin_diameter` tyhjä: 6 mm, tai pääterän levyiset, kun terä on leveämpi — reiät porataan pääterällä, joten 8 mm terä vaatii 8 mm tapit; terää kapeammiksi annetut tapit hylätään ohjeen kera, ja vanhan tallennuksen 6 mm latautuu tyhjänä) keskilinjalla aihion hukkapuussa: tappi 1 sarvien välissä kaulataskun edessä, tappi 2 perän lovessa — eivät koskaan valmiissa kappaleessa; ≥ terä + 3 mm puuta joka leikkaukseen, ≥ 8 mm aihion reunasta; paikat `build.json`:ssa |
| Tarkistus | jokainen ohjelma ajaa ennen karan käynnistystä tappi 1 → tappi 2 → tappi 1 turvakorkeudella |
| Aihio | vähintään 496 × 324 × 44 mm (ääriviiva + 15 mm joka puolelle) |
| Ääriviiva | puolet paksuudesta + 0,5 mm kummaltakin puolelta; takapuolella 6 kpl 8 × 4 mm pidiketappia |
| Jakin poraus | käsin/porausjigillä reunasta (ei G-koodissa) |
| Kaulan G-koodi | `Neck_index_pins` → `Neck_top` (kaularauta, lavan pinta 8° vain lopullisen lavan muodossa, viritinreikien merkit tai suorassa lavassa reiät) → käännä → (vintage-kaularaudalla `Neck_back_truss_rod`: pisara ja kaareva kanava takaa, rauta ja pähkinä liimataan) → `Neck_back_rough` (6 mm tasa: ensin 6,5 mm leveä ura ääriviivan ympäri nahkaan asti, sitten kaulan selkä; muu hukkapuu jää paikoilleen) → `Neck_back_finish` (6 mm pallo, 0,75 mm askel) → `Neck_back_outline` (tapit). Koneistusasetus `neck_back_cut` "ball": takaosa yhtenä ohjelmana `Neck_back` pelkällä pallopäällä, ensin rouhinta kerroksittain (enintään 3 mm, 60 % askel) ja samassa ohjelmassa viimeistely 0,75 mm askeleella, ilman terän vaihtoa (laminoidussa kaulassa myös `Headstock_back`). Koneistusasetus `neck_step_down`: kaulan oma kerrossyvyys sekä tasaterälle että pallopäälle; 0 (oletus) = kummankin terän oma |
| Rungon aihio | Ääriviiva + 15 mm joka puolelle, pidennettynä jos tapit tarvitsevat; yhteenveto ja `Body_index_pins` kertovat myös vähimmäiskoon, johon ääriviivan jyrsintä ja tapit juuri mahtuvat (imu- tai teippikiinnitykseen tai ruuveihin hukkapuussa, jota mikään ohjelma ei jyrsi) |
| Kaulan aihio | Yhteenveto ja `Neck_index_pins` kertovat kaksi kokoa: aihio, jossa on 35 mm hukkapuuta kiinnitykseen joka puolella, ja vähimmäiskoko, johon ura ja tapit juuri mahtuvat (riittää imu- tai teippikiinnitykseen tai ruuveihin lavan kärjen viereisissä kulmissa, joita mikään ohjelma ei jyrsi). Paksuus lasketaan tarpeesta (kaulan tai lavan syvin kohta liimapinnasta; `blank_thickness` voi pakottaa paksumman). Suora lapa: 20 mm lankku riittää. Kallistettu lapa kolmella tavalla: (1) yksi paksu lankku (8°: 36,6 mm), (2) kaulan 20 mm lankku + lavan alle liimattava pala tai (3) scarf-liitos; valinta `neck_blank`. Liimatussa jyrsitään ensin kaula 20 mm lankusta (tapit, kaularautaura, kaulan takapinta palan alkuun asti), sitten lavan alle liimataan lankun paksuinen pala (8°: 125 × 78 × 20 mm, 33 mm satulasta kärjen ohi), ja lapa jyrsitään omilla ohjelmillaan (`Headstock_top`, `Headstock_back_rough`, `Headstock_back_finish`) ennen koko kaulan ääriviivaa. Scarf-liitoksessa (`scarf`) lapa liimataan ensin: 20 mm lankku sahataan poikki 8° kulmaan, irtopala käännetään ja liimataan viisteelle lavaksi (sauma otelaudan alle, 132 mm satulasta), ja kaulan pinta höylätään tasaiseksi. Liimattu aihio jyrsitään taitteesta: nollapiste taiteviivalla keskilinjassa, kaksi tappia taitteen sivuilla ja yksi kantapään takana, kaula 23 mm korokkeella niin että lapa roikkuu vapaana. Lavan pinta jyrsitään vain 1 mm:n koneistusvaran verran, jolloin taite osuu tarkalleen satulan istukan taakse. Käännön jälkeen lavan alle tulee 8° kiila; kaulan selkä jyrsitään Z-nolla lankun selässä ja lavan selkä (`Headstock_back_*`) Z-nolla 20,7 mm sen yläpuolella, vain siellä missä puuta on. Yläpinta = otelaudan liimapinta; 2 mm nahka pitää kaulan kehyksessä |
| Viritinreiät | Suorassa lavassa (`headstock_angle` 0) `Neck_top` jyrsii reiät läpi (`tuner_hole_diameter`, 0,5 mm lavan takapinnan ohi). Kallistetussa lavassa vain 0,5 mm keskimerkit lavan pintaan — porataan pylväsporalla 8° kiilalla kohtisuoraan lapaan; samoin, jos tasajyrsin on reikää leveämpi |
| DXF-vienti | Jokainen build kirjoittaa `Prototype001_plan.dxf`-tiedoston (koko soitin mallin koordinaateissa millimetreinä, X satulasta perää kohti, Y kaulan poikki; jokainen osa omalla tasollaan: runko, kaula, lapa, otelauta, satula, nauhaurat, inlayt, viritinreiät, kolot päältä ja takaa, reiät päältä ja takaa, johdinreiät, veisto, portaat, muotoilut, kaiverrus, levyt, keskilinja) ja `Prototype001_covers.dxf`-tiedoston (levyt rinnakkain leikattaviksi reikineen, aukkoineen ja nimineen, 10 mm välein). AutoCAD R12 (AC1009) ASCII DXF ilman kirjastoja; web-sovellus listaa ne ladattaviksi ja komentorivi tulostaa ne |
| Lasersabluunat | Jokainen build kirjoittaa jyrsinsabluunat omina DXF-tiedostoinaan (`Template_*.dxf`, `render_template_dxfs`), 1:1 millimetreinä: rungon ääriviiva ja porauskeskiöt päältä ja takaa, kolot ikkunoina rungon ääriviivan sisällä (päältä, takaa ja kannen alta), kaula, kallistettu lapa pintansa suuntaan oikaistuna ja otelauta. Toisiaan koskevat kolot (kansiura ja kolo, mikki ja johdinura) tulevat eri sabluunoihin, ja ikkunoiden väliin jää vähintään 3 mm. Punainen `CUT` leikataan (ääriviiva viimeisenä, porauskeskiö 2 mm reikänä), sininen `MARK` vain merkitään (keskilinja, reikien koot, satula, nauhaurat, inlayt) ja vihreä `NOTES` jätetään pois (nimi ja kolojen syvyydet). Takasabluunat on piirretty takaa katsottuna. Laserin rako (kerf) asetetaan laserin omassa ohjelmassa. Web-sovelluksen Downloads-osion *Download DXF templates (.zip)* lataa kaikki DXF:t kerralla (`dxf_archive`) |
| SVG-pohja muuhun ohjelmaan | Runko- ja lapaeditorin *Export SVG* tallentaa ääriviivan SVG-pohjana 1:1 millimetreinä (`webapp.outline_template`, kuten editori näyttää: vasenkätinen peilattuna, 7- ja 8-kielisen runko levennettynä): tasolla *Outline* ääriviiva yhtenä Bézier-polkuna, jonka solmut ovat editorin kahvat (rungon Catmull-Rom ja lavan reunat ja kärki muuntuvat tarkasti), lukitulla tasolla *Reference* kaula, kaulatasku, mikit, kolot, jakki, keskilinja ja tallalinja tai kaula, satula, viritinreiät (katkoviivalla reunan vähimmäisetäisyys) ja kaularaudan kansi sekä kolme punaista kohdistusmerkkiä; rungon pohjassa lisäksi taso *Pattern*, jolla on nykyinen pintakuvio (kaiverrus) piirrettäväksi. Muokkaus Inkscapessa, Illustratorissa, Affinityssä tai CAD-ohjelmassa; *Import SVG* lukee sen takaisin (`webapp.import_outline`): kohdistusmerkit asettavat piirroksen paikalleen ja mittaan millimetrin tarkkuudella, vaikka ohjelma olisi siirtänyt tai skaalannut sen (72/96 dpi), ääriviiva on yhä `cgwOutline`-niminen polku tai suurin suljettu muoto viitetason ulkopuolella (päät enintään 3 mm erillään). Ääriviivasta tehdään editorin kahvat piirretylle viivalle: piirroksen omat solmut ensin ja lisää siellä, missä editorin käyrä poikkeaa yli 0,25 mm (murtoviivan alle 8 mm välein olevat solmut eivät ole kahvoja). Lavan reunat päättyvät samaan etäisyyteen satulasta ja kärki kulkee poikki reunan päästä toiseen; kärjen linja haetaan järjestyksessä: solmupari samalla etäisyydellä molemmilla puolilla (pohjan omat kulmat), kohta jossa sivu kääntyy kulkemaan enemmän poikki kuin pitkin, ja kärjestä taaksepäin millin välein. Kohtaavat kulmat tekevät terävän kärjen; piirroksen terävät solmut (polku kääntyy vähintään 1°, `SHARP_TURN`) reunoilla ennen kärkeä ovat reunan terävät kulmat (`"corner"`), joten Jacksonin ja Alexin pohjat palaavat kulmineen. Takaisin kääntyvä kärki (koukku) hylätään syyn kera, samoin tiedosto ilman kohdistusmerkkejä tai suljettua ääriviivaa. Muuttamattomana viety ja tuotu ääriviiva palaa täsmälleen samaksi. *Pattern*-tason viivat — sekä ääriviivan viereen muualle piirretyt muodot ja pohjaan liitetyt kuvat (tiedostoon upotettu PNG, jonka tummat alueet jäljitetään ääriviivoiksi ilman kirjastoja: kaikki värityypit ja 1–16-bittiset, yli 480 pikselin kuva luetaan lohkoina, portaat silotetaan; JPEG, linkitetty tai lomitettu kuva jätetään pois syyn kera) — tuodaan piirretyksi pintakuvioksi (`body_engraving_pattern` "drawn"), jos niitä muutettiin (muuttamattomana satunnainen kuvio jää ennalleen); tyhjä taso kytkee kaiverruksen pois, puuttuva taso ei muuta sitä; tuonti on yksi kumottava muutos |
| DXF-pohja CAD-ohjelmaan | Runko-, lapa- ja inlay-editorin *Export DXF* tallentaa pohjan DXF:nä (AutoCAD R12 ASCII, 1:1 millimetreinä, Y ylös, sama näkymä kuin SVG:ssä) samoilla tasonimillä: `cgwReference` (viitteet ja huomautukset tekstinä), `cgwMarkA`–`C` (rekisteröintimerkit), `cgwPatternLayer` (kaiverrus) ja `cgwOutline` (ääriviiva yhtenä suljettuna murtoviivana 0,005 mm:n tarkkuudella), lisäksi jokaisen editorin kahvan kohdalla piste tasolla `cgwHandles` ja jokaisen terävän solmun kohdalla myös tasolla `cgwCorners`; muuttamattomana takaisin luettuna kahvat ja kulmat ovat samat kuin SVG:stä. *Import DXF* lukee minkä tahansa ASCII-DXF:n ilman kirjastoa (`drawings.read_dxf_drawing`): LINE, ARC, CIRCLE, ELLIPSE, LWPOLYLINE/POLYLINE (pullistumat kaarina) ja SPLINE (NURBS de Boorilla, pelkät sovituspisteet luonnollisena kuutiosplinina jännepituusparametrilla kuten CAD-ohjelmat), yksiköt `$INSUNITS`:sta, sammutetut ja jäädytetyt tasot piilossa, alhaalta päin piirretyt (−Z) peilattuina, nolla-asteen kaaret ohitettuina; samalla tasolla päistään (0,05 mm) yhtyvät palat yhdistetään yhdeksi viivaksi. Binääri-DXF hylätään, blokit (INSERT) ohitetaan |
| Lavan piirretty kaiverrus | Lapaeditorin *Export SVG* -pohjassa on *Pattern*-taso (ja viitetasolla kaiverrusteksti); *Import SVG* lukee sen viivat, ääriviivan viereen piirretyt muodot ja liitetyt kuvat (tummat alueet jäljitettyinä) kenttään `headstock_engraving_lines` (X satulasta, Y, piirrettynä oikeakätisenä, vasenkätisessä peilattuna). Ne kaiverretaan tekstin kanssa samassa `Headstock_engraving`-ohjelmassa V-terällä `headstock_engraving_depth` (oletus 1 mm) syvyyteen, niiden on pysyttävä samoista kohdista irti kuin tekstin (tarkistus 0,5 mm:n välein viivaa pitkin), ja lapaeditori piirtää ne sinisellä ja kertoo, jos ne osuvat esim. viritinreikään. Tyhjennetty taso poistaa ne |
| Inlayn SVG-pohja | Inlay-editorin *Export SVG* tallentaa merkin SVG-pohjana 1:1 millimetreinä ensimmäisen merkin nauhavälissä (viitetasolla otelauta, nauhat, keskilinja ja katkoviivalla alue, jolla kulmat mahtuvat jokaiseen merkkiin; rekisteröintimerkit 15 mm satulan puolella); *Import SVG* lukee kulmat takaisin (käyrä kulmiksi 0,05 mm:n tarkkuudella, Douglas–Peucker, vähintään kolme kulmaa), siirtää katkoviivan ulkopuoliset kulmat sen sisään ja kertoo montako, ja merkistä tulee piirretty (`inlay_style` custom); muuttamattomana takaisin luettuna kulmat ovat täsmälleen samat. Pohjan sivu on vähintään huomautustensa levyinen |
| Inlay-editorin *Start from* | Listaa kaikki merkkityylit paitsi piirretyn; valittu ladataan heti (*Load* lataa uudelleen): tyyli vaihtuu ja piirretty merkki jätetään (kysytään ensin), joten editori näyttää tyylin merkin, jota voi muokata siitä eteenpäin |
| Otelaudan G-koodi | `Fretboard_index_pins` → `Fretboard_radius` (pallo, tai tasapää kun `fretboard_radius_tool` on `flat`; radat lasketaan valitulle terälle) → `Fretboard_inlays` (1 mm, 30 000 rpm, enintään 0,2 mm kerrallaan; `inlay_spindle_speed` ja `inlay_step_down` säädettävissä koneistusasetuksissa, samat myös satulan uralle ja inlay-paloille) → `Fretboard_slots` (0,6 mm, 30 000 rpm, enintään 0,2 mm kerrallaan, eli 14 kierrosta 2,7 mm:n uraan, sädettä seuraten; kierrosnopeus `fret_slot_spindle_speed`, syöttö `fret_slot_feed_rate` (300 mm/min) ja askel `fret_slot_step_down` säädettävissä koneistusasetuksissa, jottei ohut terä katkea) → `Fretboard_outline` (tapit). Z-nolla on kaikissa aihion alkuperäinen yläpinta: säteen jyrsinnän jälkeen se jää laudan ympärille, ja Z kosketetaan siihen jokaisen terän vaihdon jälkeen, ei säteen pintaan (se on kruunussa 1 mm alempana, jolloin jokainen leikkaus menisi sen verran liian syvälle). Jokainen nauhaura alkaa 1 mm laudan reunan ulkopuolelta: terä tuodaan pikaliikkeellä 1 mm säteen pinnan yläpuolelle ja syötetään sisään yksi askel kerrallaan |
| Otelaudan aihio | Koneistusasetuksissa: `fretboard_blank_length` ja `fretboard_blank_width` ostetun aihion mitat (lauta keskitetään aihioon; tyhjä = laudan ääriviiva + 35 mm joka puolelle, pidennettynä jos tapit tarvitsevat; yhteenveto ja `Fretboard_index_pins` kertovat silloin myös vähimmäiskoon imu- tai teippikiinnitykseen), `fretboard_blank_thickness` paksuus ennen sädettä (tyhjä = laudan paksuus, jolloin laudan keskilinja on aihion oma, tasoksi höylätty yläpinta; paksumpi aihio ohennetaan säteen mukana; jos säteen pinta menee pallojyrsimen Z-askelta syvemmälle, säde rouhitaan ensin kerroksittain) ja `fretboard_carrier_thickness` kantolevy: liian lyhyt aihio liimataan (tai teipataan) pidemmän kantolevyn päälle, ja kohdistustapit porataan kantolevyn läpi aihion päiden ulkopuolelle; tappiohjelman ohjeet kertovat kantolevyn vähimmäiskoon ja kuinka paljon se ulottuu aihion kummankin pään yli. 540 × 70 aihioon oletuslaudan tapit mahtuvat ilman kantolevyä (39 mm hukkaa kummassakin päässä); sivuille jää 6,9 mm, joten ääriviivaohjelma neuvoo kiinnittämään aihion alustaan teipillä |
| Inlay-palat | `Fretboard_inlay_pieces` (1 mm): piikkilanka- (myös piikkilanka 2), blokki- ja piirretyt merkit leikataan levystä (paksuus = inlay-syvyys, 2 mm), pyöreät pisteet eivät. Palat riveissä nauhajärjestyksessä, kaksipuolisella teipillä ilman pidikkeitä, näkyvä puoli ylös. Tasku ja pala seuraavat merkin ääriviivaa pyöristettynä terän säteellä molempiin suuntiin (`inlay_fit_outline`), pala 0,1 mm pienempi joka puolelta, joten se mahtuu taskuunsa |
| Ohjelmien kuvat | Pienen kappaleen (kansi tai mikin kehys) työratakuva on vähintään otsikkonsa levyinen, joten otsikko ei katkea kuvan reunaan |
| Tasokuvan osien nimet | Tasokuvan jokainen osa kertoo nimensä osoittimen alla (SVG:n `<title>`): runko, lapa, kaula, otelauta, satula, inlayt nauhoineen, viritinreiät puolineen ja numeroineen, kolot ja reiät omilla nimillään, takapuolen kolot ja reiät merkinnällä (back), kaapeli- ja sivureiät; vain nauhat ja keskiviiva ovat nimettömiä |
| Työratanäkymän ohjelma | Työratakuvan valitsimen vieressä on *Simulate*-painike näytetylle ohjelmalle (NC Viewer avautuu kuvan alle), ja alla rivi sen terästä, ajasta, leikkuumatkasta ja työvaiheista (*1 operation*, useampi *operations*, samoin *Every program* -taulukossa) |
| Ohjelmien kuvat yhteenvedosta | *Every program* -taulukon jokaisella rivillä on *Plot*-painike, joka näyttää ohjelman työratakuvan tuloksen kuvanäkymässä ja vierittää sen näkyviin |
| Työratakuvan työratojen nimet | Työratakuvan kunkin työradan leikkaukset ja pikasiirrot ovat omana ryhmänään työradan nimellä (SVG:n `<title>`), joten osoittimen alla näkyy, mihin työrataan leikkaus kuuluu (esim. *Truss-rod channel*, *Tuner bass 1 centre mark*) |
| Työratakuvan syvyysselite | Kappaleen alla on oma tila palkille, joka kertoo värien syvyyden: sininen pinnassa (0 mm), punainen syvimmässä leikkauksessa (esim. −30.0 mm), teksti *cut depth*; palkki ja tekstit piirretään suurempina suurelle kappaleelle (kuvan leveys / 200, vähintään 1), joten ne ovat luettavia sillä koolla, jolla kuva näytetään |

## Mallinnuksen tämänhetkinen tila

- FreeCAD on ensimmäinen CAD-backend; geometria pidetään mahdollisimman
  CAD-riippumattomana.
- Build tuottaa `.FCStd`-, `.step`-, Python/Macro- ja JSON-raporttitiedostot.
- Otelauta, nauhaurat, inlayt, kaularautakanava, viritinreiät, kanta, lapa ja
  runko koloineen ovat mallinnettuina; STEP sisältää kaulan, otelaudan ja
  rungon erillisinä solideina.
- Rungosta puuttuvat vielä johtokanavat kolojen välillä, kansilevyt ja
  reunapyöristykset.
- Rungon 2.5D-G-koodi, kaulan 3D-rouhinta ja pallojyrsinviimeistely sekä
  otelaudan säde, inlayt, nauhaurat ja ääriviiva syntyvät samasta
  parametrijoukosta ilman FreeCADia (`cncguitarwizard.cam`); yhteensä 13
  ohjelmaa. Yksinkertaistukset: satulahyllyn U-muoto, lavan juuren
  pyöristykset ja spoke wheel -kolo eivät ole G-koodissa.
- Kaulan lapa-pään tarkastusmuoto on 12 mm syvä sylinterillä tehty U.
  D-muodon ja U:n liittymä pyöristetään vain sylinterin kahdelta
  pystysivulta, missä ne kohtaavat nykyisen kylkipyöristyksen. U:n keskikaari,
  päät, keskipiste, säde, syvyys ja 5 mm satulahylly eivät muutu.

## Periaatteet

- Vain millimetrit.
- Parametrinen, toistettava ja valmistus ensin.
- CAD, CAM ja lopulta G-koodi samasta parametrijoukosta.
- **Measure twice. Generate once.**
