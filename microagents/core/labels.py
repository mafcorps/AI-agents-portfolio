"""Fixed titles and labels of the reports in Portuguese and Dutch. Text written by the AI is never changed here.

Reports in Spanish, French and German keep English titles.
"""
import re

ROWS = """
Approach|Abordagem|Aanpak
Audience|Público|Doelgroep
Button|Botão|Knop
Call to action|Apelo à ação|Oproep
Caption|Legenda|Bijschrift
Check|Confirmar|Controleren
Confidence|Confiança|Zekerheid
Date|Data|Datum
Description|Descrição|Beschrijving
Duration|Duração|Looptijd
Editing|Edição|Montage
Ends with|Acaba com|Eindigt met
Filming|Filmagem|Filmen
Format|Formato|Vorm
Hashtags|Hashtags|Hashtags
Hook|Início|Opening
Item|Artigo|Artikel
Keywords|Pesquisas|Zoekwoorden
Level|Nível|Niveau
Missing|Falta|Ontbreekt
Not checked|Não verificado|Niet gecontroleerd
Pages|Páginas|Pagina's
Paid by|Pago por|Betaald door
Parties|Partes|Partijen
Past cases used|Casos anteriores usados|Gebruikte eerdere gevallen
Platform|Plataforma|Platform
Prepared by|Preparado por|Opgesteld door
Prepared for|Preparado para|Opgesteld voor
Rating|Classificação|Beoordeling
Reference|Referência|Referentie
Script|Guião|Script
Send to|Enviar para|Sturen naar
Severity|Gravidade|Ernst
Starts with|Começa com|Begint met
Subject|Assunto|Onderwerp
Time|Tempo|Tijd
To|Para|Aan
Topic|Tema|Onderwerp
Total cost|Custo total|Totale kosten
Visual|Imagem|Beeld
When|Quando|Wanneer
Why|Porquê|Waarom
Ask the client|Perguntar ao cliente|Vragen aan de klant
Ask the owner|Perguntar ao dono|Vragen aan de eigenaar
Before sending|Antes de enviar|Voor het versturen
Biggest opportunities|Maiores oportunidades|Grootste kansen
By category|Por categoria|Per categorie
Calendar|Calendário|Kalender
Clauses to look at|Cláusulas a ver com atenção|Bepalingen om op te letten
Commercial proposal|Proposta comercial|Offerte
Connection request|Pedido de contacto|Contactverzoek
Content pillars|Temas principais|Hoofdthema's
Contradictions|Contradições|Tegenstrijdigheden
Deadlines|Prazos|Termijnen
Decisions|Decisões|Besluiten
Deliverables|O que entregamos|Wat we leveren
Email to the manager|Email para o responsável|E-mail aan de manager
Findings|O que encontrámos|Bevindingen
First 30 days|Primeiros 30 dias|Eerste 30 dagen
First 7 days|Primeiros 7 dias|Eerste 7 dagen
First 90 days|Primeiros 90 dias|Eerste 90 dagen
First message|Primeira mensagem|Eerste bericht
First reply|Primeira resposta|Eerste antwoord
Follow-up|Seguimento|Opvolging
For a lawyer|Para um advogado|Voor een jurist
For the team|Para a equipa|Voor het team
Internal notes: do not send|Notas internas: não enviar|Interne notities: niet versturen
Investment|Investimento|Investering
Invoices|Faturas|Facturen
Later|Mais tarde|Later
LinkedIn carousel|Carrossel para o LinkedIn|LinkedIn-carrousel
Missing in your documents|Falta nos teus documentos|Ontbreekt in je documenten
Missing information|Informação em falta|Ontbrekende informatie
Next meeting|Próxima reunião|Volgende vergadering
Next steps|Próximos passos|Volgende stappen
Not included|Não incluído|Niet inbegrepen
Open questions|Perguntas em aberto|Open vragen
Our solution|A nossa solução|Onze oplossing
Passages to check|Passagens a confirmar|Passages om te controleren
Plan|Plano|Planning
Possible needs|Possíveis necessidades|Mogelijke behoeften
Posts|Publicações|Berichten
Profile description, ready to paste|Descrição do perfil, pronta a colar|Profielbeschrijving, klaar om te plakken
Proof|Prova|Bewijs
Public reply|Resposta pública|Openbaar antwoord
Questions|Perguntas|Vragen
Questions before signing|Perguntas antes de assinar|Vragen voor het tekenen
Questions to send|Perguntas a enviar|Vragen om te versturen
Read from the message|Lido na mensagem|Uit het bericht gehaald
Recommendations|Recomendações|Aanbevelingen
Repeated complaints|Queixas repetidas|Herhaalde klachten
Reply templates|Modelos de resposta|Antwoordsjablonen
Reply to the customer|Resposta ao cliente|Antwoord aan de klant
Return slip|Folha de devolução|Retourformulier
Risks|Riscos|Risico's
Rules to know|Regras a saber|Regels om te kennen
Sales email|Email de vendas|Verkoopmail
Scope|O que está incluído|Wat is inbegrepen
Sentences from the article|Frases do artigo|Zinnen uit het artikel
Signals|Sinais|Signalen
Sources|Fontes|Bronnen
Suggested, not decided|Sugerido, não decidido|Voorgesteld, niet besloten
Summary|Resumo|Samenvatting
Tasks|Tarefas|Taken
Terms|Condições|Voorwaarden
Term list|Lista de termos|Woordenlijst
Timeline|Prazos|Planning
Tips|Dicas|Tips
To check|A confirmar|Te controleren
Today|Hoje|Vandaag
Tools|Ferramentas|Hulpmiddelen
Topics whose usual words do not appear|Temas cujas palavras habituais não aparecem|Onderwerpen waarvan de gebruikelijke woorden ontbreken
Trends with a source|Tendências com fonte|Trends met bron
Verified facts|Factos confirmados|Bevestigde feiten
Verify before contact|Confirmar antes do contacto|Controleren voor het contact
What customers say|O que dizem os clientes|Wat klanten zeggen
What to measure|O que medir|Wat te meten
What went wrong, according to the customer|O que correu mal, segundo o cliente|Wat er misging volgens de klant
X thread|Publicações para o X|X-draadje
Your needs|O que precisa|Uw wensen
Central message|Mensagem central|Kernboodschap
Evidence|Evidência|Bewijs
Follow-up question|Pergunta seguinte|Vervolgvraag
Likely concern|Preocupação provável|Waarschijnlijke zorg
Need|Necessidade|Behoefte
Negative|Negativa|Negatief
Neutral|Neutra|Neutraal
Positive|Positiva|Positief
Next step|Próximo passo|Volgende stap
Overdue|Em atraso|Achterstallig
Profile completeness|Perfil completo|Volledigheid van het profiel
FOUND|ENCONTRADO|GEVONDEN
NOT FOUND|NÃO ENCONTRADO|NIET GEVONDEN
Direct buying intent found|Intenção de compra encontrada|Directe koopintentie gevonden
No signal found|Nenhum sinal encontrado|Geen signaal gevonden
Possible need, not confirmed|Possível necessidade, por confirmar|Mogelijke behoefte, niet bevestigd
Only general news, no buying intent|Só notícias gerais, sem intenção de compra|Alleen algemeen nieuws, geen koopintentie
Action|Ação|Actie
Activity|Atividade|Activiteit
Amount|Valor|Bedrag
Answer|Resposta|Antwoord
As said|Como foi dito|Zoals gezegd
Ask for|O que pedir|Wat te vragen
Candidate|Candidato|Kandidaat
Category|Categoria|Categorie
Characters|Caracteres|Tekens
Clause|Cláusula|Bepaling
Company|Empresa|Bedrijf
Criterion|Critério|Criterium
Customer|Cliente|Klant
Day|Dia|Dag
Deadline|Prazo|Deadline
Deliverable|Entrega|Onderdeel
Due|Vencimento|Vervaldatum
Employee|Colaborador|Medewerker
Evidence score|Pontos de evidência|Bewijsscore
Exact words|Palavras exatas|Letterlijke tekst
Fact|Facto|Feit
File|Ficheiro|Bestand
How you help|Como ajuda|Hoe je helpt
Intent|Intenção|Intentie
Invoice|Fatura|Factuur
Look at first|Ver primeiro|Eerst bekijken
Must-have|Obrigatório|Vereist
Must-haves with clear evidence|Obrigatórios com evidência clara|Vereisten met duidelijk bewijs
Original|Original|Origineel
Owner|Responsável|Verantwoordelijke
Page|Página|Pagina
Part|Parte|Onderdeel
Pillar|Tema|Thema
Points|Pontos|Punten
Position|Posição|Positie
Quote|Citação|Citaat
Reason|Motivo|Reden
Requirement|Requisito|Eis
Risk|Risco|Risico
Row|Linha|Regel
Rule|Regra|Regel
Score|Pontos|Score
Seconds|Segundos|Seconden
Source|Fonte|Bron
Status|Estado|Status
Task|Tarefa|Taak
Text|Texto|Tekst
Theme|Tema|Thema
Title|Título|Titel
Tool|Ferramenta|Hulpmiddel
Total|Total|Totaal
Translation|Tradução|Vertaling
Type|Tipo|Type
Vendor|Fornecedor|Leverancier
What|O quê|Wat
What it means|O que significa|Wat het betekent
With|Com|Met
Headline|Título|Kop
Interview questions|Perguntas para a entrevista|Vragen voor het gesprek
Unclear|Pouco claro|Onduidelijk
Subjects|Assuntos|Onderwerpen
Preview|Pré-visualização|Voorbeeldtekst
Delivery time|Prazo de entrega|Levertijd
Not in the total|Fora do total|Niet in het totaal
"""
CELLS = """
Yes|Sim|Ja
No|Não|Nee
High|Alto|Hoog
Medium|Médio|Gemiddeld
Low|Baixo|Laag
Critical|Crítica|Kritiek
Confirmed|Confirmado|Bevestigd
Proposed, subject to confirmation|Proposto, por confirmar|Voorgesteld, nog te bevestigen
To be confirmed|Por confirmar|Nog te bevestigen
To be agreed|A combinar|Nader af te spreken
None.|Nenhum.|Geen.
none|nenhum|geen
nothing|nada|niets
nothing found|nada encontrado|niets gevonden
Not provided|Não indicado|Niet opgegeven
not set|por definir|niet ingesteld
customer|cliente|klant
shop|loja|winkel
clear|clara|duidelijk
partial|parcial|gedeeltelijk
positive|positivo|positief
negative|negativo|negatief
supported|com prova|met bewijs
hypothesis|hipótese|hypothese
check|confirmar|controleren
missing|em falta|ontbreekt
Already paid|Já está paga|Al betaald
Not overdue yet|Ainda não venceu|Nog niet vervallen
Budget|Orçamento|Budget
Timeline|Prazo|Termijn
Role|Função|Rol
Fit|Adequação|Geschiktheid
above minimum|acima do mínimo|boven het minimum
around minimum|perto do mínimo|rond het minimum
below minimum|abaixo do mínimo|onder het minimum
unknown|não se sabe|onbekend
within 1 month|dentro de 1 mês|binnen 1 maand
1 to 3 months|1 a 3 meses|1 tot 3 maanden
later|mais tarde|later
decision maker|quem decide|beslisser
influencer|influencia a decisão|beïnvloeder
researcher|só recolhe informação|verzamelt informatie
strong|forte|sterk
weak|fraca|zwak
Contact today.|Contactar hoje.|Vandaag contact opnemen.
Contact this week.|Contactar esta semana.|Deze week contact opnemen.
Send a polite reply.|Enviar uma resposta simpática.|Een beleefd antwoord sturen.
remind|lembrar|herinneren
skip|saltar|overslaan
review|rever|nakijken
Handbook|Manual|Handboek
Suggestion|Sugestão|Suggestie
Read as well|Ler também|Ook lezen
No evidence in the CV|Sem evidência no CV|Geen bewijs in het cv
No category|Sem categoria|Geen categorie
No date|Sem data|Geen datum
Meals|Refeições|Maaltijden
Travel|Viagens|Reizen
Office|Escritório|Kantoor
Not mentioned|Não referido|Niet genoemd
No confirmed decision.|Nenhuma decisão confirmada.|Geen bevestigd besluit.
No pattern can be shown with the complaints supplied.|Não se vê nenhum padrão nas queixas indicadas.|In deze klachten is geen patroon te zien.
No refund was made or authorised.|Não foi feito nem autorizado nenhum reembolso.|Er is niets terugbetaald of toegezegd.
No reviews were supplied.|Não foram indicadas avaliações.|Er zijn geen beoordelingen aangeleverd.
No sales history was supplied, so every confidence level is Low.|Não foi indicado histórico de vendas, por isso a confiança é sempre Baixa.|Er is geen verkoopgeschiedenis, daarom is de zekerheid overal Laag.
Nothing was added from the message.|Nada foi acrescentado a partir da mensagem.|Er is niets uit het bericht toegevoegd.
A signal is a reason to ask, not proof that a company will buy.|Um sinal é um motivo para perguntar, não uma prova de que a empresa vai comprar.|Een signaal is een reden om te vragen, geen bewijs dat een bedrijf gaat kopen.
This is not a certified translation.|Isto não é uma tradução certificada.|Dit is geen beëdigde vertaling.
This is not a postage label.|Isto não é uma etiqueta de envio.|Dit is geen verzendlabel.
This is not legal advice.|Isto não é aconselhamento jurídico.|Dit is geen juridisch advies.
Nothing needs a check.|Nada precisa de verificação.|Er hoeft niets nagekeken te worden.
"""
PATTERNS = [  # whole titles and lines with a changing part
    (r"Ads for (.+)", r"Anúncios para \1", r"Advertenties voor \1"), (r"(\d+)-day plan for (.+)", r"Plano de \1 dias para \2", r"Plan van \1 dagen voor \2"), (r"Day (\d+): (.+)", r"Dia \1: \2", r"Dag \1: \2"),
    (r"Meta ad (\d+): (.+)", r"Anúncio Meta \1: \2", r"Meta-advertentie \1: \2"), (r"Google ad (\d+): (.+)", r"Anúncio Google \1: \2", r"Google-advertentie \1: \2"), (r"Local search report: (.+)", r"Relatório do perfil no Google: \1", r"Rapport Google-profiel: \1"),
    (r"Lead report: (.+)", r"Relatório do potencial cliente: \1", r"Leadrapport: \1"), (r"How to answer: (.+)", r"Como responder: \1", r"Zo antwoord je: \1"), (r"Payment reminders: (.+)", r"Lembretes de pagamento: \1", r"Betalingsherinneringen: \1"),
    (r"Draft for (.+)", r"Rascunho para \1", r"Concept voor \1"), (r"Review report: (.+)", r"Relatório da avaliação: \1", r"Rapport beoordeling: \1"), (r"Clips from (.+)", r"Clips de \1", r"Clips uit \1"), (r"Buying signals: (.+)", r"Sinais de compra: \1", r"Koopsignalen: \1"),
    (r"(Hot|Warm|Cold): (\d+) out of 100", {"Hot": "Quente", "Warm": "Morno", "Cold": "Frio"}, {"Hot": "Heet", "Warm": "Warm", "Cold": "Koud"}), (r"CV overview: (.+)", r"Resumo dos CV: \1", r"Overzicht cv's: \1"), (r"Candidate (\d+)", r"Candidato \1", r"Kandidaat \1"),
    (r"Minutes: (.+)", r"Ata: \1", r"Notulen: \1"), (r"Contract check \((.+)\)", r"Verificação do contrato (\1)", r"Contractcontrole (\1)"), (r"First week of (.+)", r"Primeira semana de \1", r"Eerste week van \1"), (r"For (?!a lawyer$|the team$)(.+)", r"Para \1", r"Voor \1"),
    (r"Expense check: (.+)", r"Verificação de despesas: \1", r"Controle uitgaven: \1"), (r"(\d+)\. (.+) \(recommended\)", r"\1. \2 (recomendado)", r"\1. \2 (aanbevolen)"), (r"Return (\S+): eligible", r"Devolução \1: aceite", r"Retour \1: akkoord"),
    (r"Return (\S+): needs review", r"Devolução \1: precisa de revisão", r"Retour \1: moet worden nagekeken"), (r"Return (\S+): not eligible", r"Devolução \1: não aceite", r"Retour \1: niet akkoord"),
    (r"(\d+) of 750 characters", r"\1 de 750 caracteres", r"\1 van 750 tekens"),
]
CELL_PATTERNS = [(r"(\d+) days overdue", r"\1 dias de atraso", r"\1 dagen te laat"), (r"(\d+) of (\d+)", r"\1 de \2", r"\1 van \2"), (r"Amount (.+) can be read in two ways", r"O valor \1 pode ser lido de duas maneiras", r"Het bedrag \1 kan op twee manieren gelezen worden"),
                 (r"Handbook, page (\d+)", r"Manual, página \1", r"Handboek, pagina \1"), (r"(.+) over the (.+) limit of (.+)", r"\1 acima do limite de \3 (\2)", r"\1 boven de grens van \3 (\2)"), (r"No receipt, needed from (.+)", r"Falta o recibo, obrigatório a partir de \1", r"Geen bon, verplicht vanaf \1"),
                 (r"Possible duplicate of (.+)", r"Possível repetição de \1", r"Mogelijk dubbel met \1"), (r"Same invoice number as row (\d+)", r"Mesmo número de fatura da linha \1", r"Zelfde factuurnummer als regel \1")]
COL = {"Portuguese": 0, "Dutch": 1}


def _read(raw):
    return {a: (b, c) for a, b, c in (line.split("|") for line in raw.strip().splitlines())}


LABELS, FIXED = _read(ROWS), _read(CELLS)
WHOLE = {**LABELS, **FIXED}


def translate(md: str, language: str) -> str:
    """Translate only the fixed parts: titles, table headers, labels before a colon and known fixed answers."""
    if language not in COL:
        return md
    n = COL[language]

    def whole(s, words=WHOLE):
        return words[s][n] if s in words else s

    def cell(s, words):
        new = whole(s, words)
        if new == s and words is FIXED:
            for p in CELL_PATTERNS:
                if m := re.fullmatch(p[0], s):
                    return m.expand(p[n + 1])
        return new

    def title(s):
        if s in LABELS:
            return LABELS[s][n]
        for p in PATTERNS:
            m = re.fullmatch(p[0], s)
            if m:
                if isinstance(p[n + 1], dict):
                    return f"{p[n + 1][m[1]]}: {m[2]} {('de', 'van de')[n]} 100"
                return m.expand(p[n + 1])
        return s

    def labelled(m):
        return m[1] + (LABELS[m[2]][n] if m[2] in LABELS else m[2]) + m[3] + whole(m[4], FIXED)

    out, before = [], ""
    for line in md.split("\n"):
        new = line
        if m := re.match(r"(#+ )(.+)", line):
            new = m[1] + title(m[2])
        elif line.startswith("| ") and line.endswith(" |") and " --- " not in line:
            words = LABELS if not before.startswith("|") else FIXED
            new = "| " + " | ".join(cell(c, words) for c in line[2:-2].split(" | ")) + " |"
        elif m := re.match(r"(- |\*\*|)([A-Z][^:*]{1,40})(:\*\* |: |:\*\*$|:$)(.*)", line):
            new = labelled(m)
        elif m := re.fullmatch(r"\*\*(.+?)(\.?)\*\*(.*)", line):
            new = f"**{whole(m[1])}{m[2]}**{m[3]}"
        elif line in FIXED:
            new = FIXED[line][n]
        elif t := title(line) if re.fullmatch(r"\d+ of 750 characters", line) else "":
            new = t
        out.append(new)
        before = line
    return "\n".join(out)
