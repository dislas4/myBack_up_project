// Données extraites par le modèle OCR/PDF pour tous les documents
export interface Traveler {
  civilite: string;
  nom: string;
  prenom: string;
  dateNaissance: string;
  email: string;
  telephone: string;
  paysResidence: string;
  languePreferee: string;
  role?: string;
  identifiantBeneficiaire?: string;
}

export interface ExtractedDocument {
  id: string;
  filename: string;
  docTitle: string;
  caseTested: string;
  expectedResult: string;
  emailSubject: string;
  confidence_score?: number;
  anomalies?: string[];
  source_type?: string;
  rawParagraphs: string[];
  contract: {
    partenaire?: string;
    referenceContrat?: string;
    referenceDossier?: string;
    dateSouscription?: string;
    produitAssurance?: string;
    statutContrat?: string;
    debutCouverture?: string;
    finCouverture?: string;
    formule?: string;
    dateModification?: string;
    anciennesDatesCouverture?: string;
    nouvellesDatesCouverture?: string;
    dateAnnulation?: string;
    motifAnnulation?: string;
    dateRetractation?: string;
    codeActivationConcerne?: string;
    dateEnvoiCode?: string;
    expirationCode?: string;
    typeDemande?: string;
    dureeMaximaleParVoyage?: string;
    identifiantNotification?: string;
    numeroEnvoi?: string;
    nombreBeneficiaires?: string;
  };
  travelers: Traveler[];
  trip: {
    destination?: string;
    villeArrivee?: string;
    dateDepart?: string;
    dateRetour?: string;
    nombreVoyageurs?: string;
    agenceDistributrice?: string;
    referenceReservation?: string;
  };
  mybakup: {
    accesInclus?: string;
    fraisAcces?: string;
    paiementConsultations?: string;
    activationAutomatique?: string;
    invitationVoyageur?: string;
  };
}

export const INITIAL_DOCUMENTS: ExtractedDocument[] = [
  {
    "id": "01",
    "filename": "Assurever_Doc_01_Nouvelle_souscription_individuelle.docx",
    "docTitle": "Document d\u2019assurance n\u00b0 01 : Nouvelle souscription individuelle",
    "caseTested": "Nouvelle souscription : cr\u00e9ation du dossier assur\u00e9 et envoi de l\u2019invitation d\u2019activation.",
    "expectedResult": "\u2022 Cr\u00e9ation du dossier assur\u00e9 MyBakup (sans doublon). \u2022 G\u00e9n\u00e9ration d\u2019un code unique, limit\u00e9 dans le temps, reli\u00e9 au contrat. \u2022 Envoi de l\u2019invitation \u00e0 camille.dubois@example.com et journalisation du r\u00e9sultat.",
    "emailSubject": "[TEST] Nouvelle souscription Assurever \u2013 Activation MyBakup",
    "rawParagraphs": [
      "Document d\u2019assurance n\u00b0 01 : Nouvelle souscription individuelle",
      "Nouvelle souscription : cr\u00e9ation du dossier assur\u00e9 et envoi de l\u2019invitation d\u2019activation.",
      "\u2022 Cr\u00e9ation du dossier assur\u00e9 MyBakup (sans doublon). \u2022 G\u00e9n\u00e9ration d\u2019un code unique, limit\u00e9 dans le temps, reli\u00e9 au contrat. \u2022 Envoi de l\u2019invitation \u00e0 camille.dubois@example.com et journalisation du r\u00e9sultat."
    ],
    "contract": {
      "partenaire": "ASSUREVER",
      "referenceContrat": "ASV-2026-00150001",
      "referenceDossier": "DOS-2026-790001",
      "dateSouscription": "02/11/2026",
      "produitAssurance": "Assurance Voyage Multirisque",
      "statutContrat": "Actif",
      "debutCouverture": "05/12/2026",
      "finCouverture": "19/12/2026",
      "formule": "Standard",
      "dateModification": "",
      "anciennesDatesCouverture": "",
      "nouvellesDatesCouverture": "",
      "dateAnnulation": "",
      "motifAnnulation": "",
      "dateRetractation": "",
      "codeActivationConcerne": "",
      "dateEnvoiCode": "",
      "expirationCode": "",
      "typeDemande": "",
      "dureeMaximaleParVoyage": "",
      "identifiantNotification": "",
      "numeroEnvoi": "",
      "nombreBeneficiaires": "1"
    },
    "travelers": [
      {
        "civilite": "Madame",
        "nom": "DUBOIS",
        "prenom": "Camille",
        "dateNaissance": "23/09/1991",
        "email": "camille.dubois@example.com",
        "telephone": "+33 6 00 00 00 01",
        "paysResidence": "France",
        "languePreferee": "Fran\u00e7ais",
        "role": "Souscripteur principal",
        "identifiantBeneficiaire": "BEN-150001-1"
      }
    ],
    "trip": {
      "destination": "Espagne",
      "villeArrivee": "Barcelone",
      "dateDepart": "05/12/2026",
      "dateRetour": "19/12/2026",
      "nombreVoyageurs": "1",
      "agenceDistributrice": "Agence Voyage D\u00e9mo",
      "referenceReservation": "VOY-460101"
    },
    "mybakup": {
      "accesInclus": "Oui",
      "fraisAcces": "0 \u20ac",
      "paiementConsultations": "Selon les conditions contractuelles",
      "activationAutomatique": "Oui (hypoth\u00e8se de test)",
      "invitationVoyageur": "Oui (hypoth\u00e8se de test)"
    }
  },
  {
    "id": "02",
    "filename": "Assurever_Doc_02_Message_recu_en_double.docx",
    "docTitle": "Document d\u2019assurance n\u00b0 02 : M\u00eame message re\u00e7u deux fois (doublon)",
    "caseTested": "R\u00e9ception du m\u00eame message deux fois : aucune activation en double.",
    "expectedResult": "\u2022 Le second envoi est reconnu comme identique (m\u00eame r\u00e9f\u00e9rence contrat et m\u00eame identifiant de notification). \u2022 Aucun deuxi\u00e8me dossier, aucun deuxi\u00e8me code, aucune deuxi\u00e8me invitation. \u2022 Le doublon est journalis\u00e9 comme \u00ab ignor\u00e9 \u00bb.",
    "emailSubject": "[TEST] Nouvelle souscription Assurever \u2013 Activation MyBakup (envoi 2/2)",
    "rawParagraphs": [
      "Document d\u2019assurance n\u00b0 02 : M\u00eame message re\u00e7u deux fois (doublon)",
      "R\u00e9ception du m\u00eame message deux fois : aucune activation en double.",
      "\u2022 Le second envoi est reconnu comme identique (m\u00eame r\u00e9f\u00e9rence contrat et m\u00eame identifiant de notification). \u2022 Aucun deuxi\u00e8me dossier, aucun deuxi\u00e8me code, aucune deuxi\u00e8me invitation. \u2022 Le doublon est journalis\u00e9 comme \u00ab ignor\u00e9 \u00bb."
    ],
    "contract": {
      "partenaire": "ASSUREVER",
      "referenceContrat": "ASV-2026-00150002",
      "referenceDossier": "DOS-2026-790002",
      "dateSouscription": "04/11/2026",
      "produitAssurance": "Assurance Voyage Multirisque",
      "statutContrat": "Actif",
      "debutCouverture": "10/01/2027",
      "finCouverture": "31/01/2027",
      "formule": "Standard",
      "dateModification": "",
      "anciennesDatesCouverture": "",
      "nouvellesDatesCouverture": "",
      "dateAnnulation": "",
      "motifAnnulation": "",
      "dateRetractation": "",
      "codeActivationConcerne": "",
      "dateEnvoiCode": "",
      "expirationCode": "",
      "typeDemande": "",
      "dureeMaximaleParVoyage": "",
      "identifiantNotification": "NOTIF-2026-00220",
      "numeroEnvoi": "2 sur 2 (renvoi automatique)",
      "nombreBeneficiaires": "1"
    },
    "travelers": [
      {
        "civilite": "Monsieur",
        "nom": "LEROY",
        "prenom": "Julien",
        "dateNaissance": "05/02/1985",
        "email": "julien.leroy@example.com",
        "telephone": "+33 6 00 00 00 02",
        "paysResidence": "France",
        "languePreferee": "Fran\u00e7ais",
        "role": "Souscripteur principal",
        "identifiantBeneficiaire": "BEN-150002-1"
      }
    ],
    "trip": {
      "destination": "Tha\u00eflande",
      "villeArrivee": "Bangkok",
      "dateDepart": "10/01/2027",
      "dateRetour": "31/01/2027",
      "nombreVoyageurs": "1",
      "agenceDistributrice": "Agence Voyage D\u00e9mo",
      "referenceReservation": "VOY-460102"
    },
    "mybakup": {
      "accesInclus": "Oui",
      "fraisAcces": "0 \u20ac",
      "paiementConsultations": "Selon les conditions contractuelles",
      "activationAutomatique": "Oui (hypoth\u00e8se de test)",
      "invitationVoyageur": "Oui (hypoth\u00e8se de test)"
    }
  },
  {
    "id": "03",
    "filename": "Assurever_Doc_03_Modification_des_dates.docx",
    "docTitle": "Document d\u2019assurance n\u00b0 03 : Contrat modifi\u00e9 : changement de dates",
    "caseTested": "Contrat modifi\u00e9 : mise \u00e0 jour du dossier et des droits selon la politique convenue.",
    "expectedResult": "\u2022 Mise \u00e0 jour du dossier existant, sans cr\u00e9ation de doublon. \u2022 Alignement de la p\u00e9riode d\u2019acc\u00e8s MyBakup sur les nouvelles dates de couverture. \u2022 Le code d\u00e9j\u00e0 \u00e9mis reste valable ou est r\u00e9\u00e9mis selon la politique convenue avec Assurever.",
    "emailSubject": "[TEST] Modification de souscription Assurever \u2013 Mise \u00e0 jour MyBakup",
    "rawParagraphs": [
      "Document d\u2019assurance n\u00b0 03 : Contrat modifi\u00e9 : changement de dates",
      "Contrat modifi\u00e9 : mise \u00e0 jour du dossier et des droits selon la politique convenue.",
      "\u2022 Mise \u00e0 jour du dossier existant, sans cr\u00e9ation de doublon. \u2022 Alignement de la p\u00e9riode d\u2019acc\u00e8s MyBakup sur les nouvelles dates de couverture. \u2022 Le code d\u00e9j\u00e0 \u00e9mis reste valable ou est r\u00e9\u00e9mis selon la politique convenue avec Assurever."
    ],
    "contract": {
      "partenaire": "ASSUREVER",
      "referenceContrat": "ASV-2026-00150003",
      "referenceDossier": "DOS-2026-790003",
      "dateSouscription": "30/10/2026",
      "produitAssurance": "Assurance Voyage Multirisque",
      "statutContrat": "Modifi\u00e9",
      "debutCouverture": "20/12/2026",
      "finCouverture": "03/01/2027",
      "formule": "Standard",
      "dateModification": "18/11/2026",
      "anciennesDatesCouverture": "15/12/2026 au 29/12/2026",
      "nouvellesDatesCouverture": "20/12/2026 au 03/01/2027",
      "dateAnnulation": "",
      "motifAnnulation": "",
      "dateRetractation": "",
      "codeActivationConcerne": "",
      "dateEnvoiCode": "",
      "expirationCode": "",
      "typeDemande": "",
      "dureeMaximaleParVoyage": "",
      "identifiantNotification": "",
      "numeroEnvoi": "",
      "nombreBeneficiaires": "1"
    },
    "travelers": [
      {
        "civilite": "Madame",
        "nom": "BERNARD",
        "prenom": "Sophie",
        "dateNaissance": "17/07/1979",
        "email": "sophie.bernard@example.com",
        "telephone": "+33 6 00 00 00 03",
        "paysResidence": "France",
        "languePreferee": "Fran\u00e7ais",
        "role": "Souscripteur principal",
        "identifiantBeneficiaire": "BEN-150003-1"
      }
    ],
    "trip": {
      "destination": "Mexique",
      "villeArrivee": "Mexico",
      "dateDepart": "20/12/2026",
      "dateRetour": "03/01/2027",
      "nombreVoyageurs": "1",
      "agenceDistributrice": "Agence Voyage D\u00e9mo",
      "referenceReservation": "VOY-460103"
    },
    "mybakup": {
      "accesInclus": "Oui",
      "fraisAcces": "0 \u20ac",
      "paiementConsultations": "Selon les conditions contractuelles",
      "activationAutomatique": "Oui (hypoth\u00e8se de test)",
      "invitationVoyageur": "Oui (hypoth\u00e8se de test)"
    }
  },
  {
    "id": "04",
    "filename": "Assurever_Doc_04_Annulation_de_contrat.docx",
    "docTitle": "Document d\u2019assurance n\u00b0 04 : Contrat annul\u00e9 : r\u00e9vocation des droits",
    "caseTested": "Contrat annul\u00e9 : r\u00e9vocation des droits d\u2019acc\u00e8s MyBakup.",
    "expectedResult": "\u2022 Passage du dossier au statut \u00ab r\u00e9voqu\u00e9 \u00bb \u00e0 la date d\u2019annulation. \u2022 Invalidation du code d\u2019activation s\u2019il n\u2019a pas \u00e9t\u00e9 utilis\u00e9 ; d\u00e9sactivation de l\u2019acc\u00e8s s\u2019il l\u2019a \u00e9t\u00e9. \u2022 Information \u00e9ventuelle du voyageur selon le texte convenu avec Assurever.",
    "emailSubject": "[TEST] Annulation de souscription Assurever \u2013 R\u00e9vocation MyBakup",
    "rawParagraphs": [
      "Document d\u2019assurance n\u00b0 04 : Contrat annul\u00e9 : r\u00e9vocation des droits",
      "Contrat annul\u00e9 : r\u00e9vocation des droits d\u2019acc\u00e8s MyBakup.",
      "\u2022 Passage du dossier au statut \u00ab r\u00e9voqu\u00e9 \u00bb \u00e0 la date d\u2019annulation. \u2022 Invalidation du code d\u2019activation s\u2019il n\u2019a pas \u00e9t\u00e9 utilis\u00e9 ; d\u00e9sactivation de l\u2019acc\u00e8s s\u2019il l\u2019a \u00e9t\u00e9. \u2022 Information \u00e9ventuelle du voyageur selon le texte convenu avec Assurever."
    ],
    "contract": {
      "partenaire": "ASSUREVER",
      "referenceContrat": "ASV-2026-00150004",
      "referenceDossier": "DOS-2026-790004",
      "dateSouscription": "27/10/2026",
      "produitAssurance": "Assurance Voyage Multirisque",
      "statutContrat": "Annul\u00e9",
      "debutCouverture": "12/12/2026",
      "finCouverture": "26/12/2026",
      "formule": "Standard",
      "dateModification": "",
      "anciennesDatesCouverture": "",
      "nouvellesDatesCouverture": "",
      "dateAnnulation": "17/11/2026",
      "motifAnnulation": "Voyage annul\u00e9 par le voyageur",
      "dateRetractation": "",
      "codeActivationConcerne": "",
      "dateEnvoiCode": "",
      "expirationCode": "",
      "typeDemande": "",
      "dureeMaximaleParVoyage": "",
      "identifiantNotification": "",
      "numeroEnvoi": "",
      "nombreBeneficiaires": "1"
    },
    "travelers": [
      {
        "civilite": "Monsieur",
        "nom": "PETIT",
        "prenom": "Nicolas",
        "dateNaissance": "30/11/1983",
        "email": "nicolas.petit@example.com",
        "telephone": "+33 6 00 00 00 04",
        "paysResidence": "France",
        "languePreferee": "Fran\u00e7ais",
        "role": "Souscripteur principal",
        "identifiantBeneficiaire": "BEN-150004-1"
      }
    ],
    "trip": {
      "destination": "Vietnam",
      "villeArrivee": "H\u00f4 Chi Minh-Ville",
      "dateDepart": "12/12/2026",
      "dateRetour": "26/12/2026",
      "nombreVoyageurs": "1",
      "agenceDistributrice": "Agence Voyage D\u00e9mo",
      "referenceReservation": "VOY-460104"
    },
    "mybakup": {
      "accesInclus": "Non (acc\u00e8s \u00e0 r\u00e9voquer)",
      "fraisAcces": "0 \u20ac",
      "paiementConsultations": "Selon les conditions contractuelles",
      "activationAutomatique": "Non applicable",
      "invitationVoyageur": "Non"
    }
  },
  {
    "id": "05",
    "filename": "Assurever_Doc_05_Contrat_familial.docx",
    "docTitle": "Document d\u2019assurance n\u00b0 05 : Contrat familial : plusieurs b\u00e9n\u00e9ficiaires",
    "caseTested": "Contrat familial : \u00e9mission et association des acc\u00e8s \u00e0 chaque b\u00e9n\u00e9ficiaire.",
    "expectedResult": "\u2022 Un dossier par b\u00e9n\u00e9ficiaire, tous rattach\u00e9s au contrat ASV-2026-00150005. \u2022 Un code unique par b\u00e9n\u00e9ficiaire adulte ; r\u00e8gle \u00e0 d\u00e9finir pour les mineurs (acc\u00e8s via le repr\u00e9sentant l\u00e9gal). \u2022 Aucune confusion entre les b\u00e9n\u00e9ficiaires, m\u00eame nom de famille.",
    "emailSubject": "[TEST] Nouvelle souscription familiale Assurever \u2013 Activation MyBakup",
    "rawParagraphs": [
      "Document d\u2019assurance n\u00b0 05 : Contrat familial : plusieurs b\u00e9n\u00e9ficiaires",
      "Contrat familial : \u00e9mission et association des acc\u00e8s \u00e0 chaque b\u00e9n\u00e9ficiaire.",
      "\u2022 Un dossier par b\u00e9n\u00e9ficiaire, tous rattach\u00e9s au contrat ASV-2026-00150005. \u2022 Un code unique par b\u00e9n\u00e9ficiaire adulte ; r\u00e8gle \u00e0 d\u00e9finir pour les mineurs (acc\u00e8s via le repr\u00e9sentant l\u00e9gal). \u2022 Aucune confusion entre les b\u00e9n\u00e9ficiaires, m\u00eame nom de famille."
    ],
    "contract": {
      "partenaire": "ASSUREVER",
      "referenceContrat": "ASV-2026-00150005",
      "referenceDossier": "DOS-2026-790005",
      "dateSouscription": "06/11/2026",
      "produitAssurance": "Assurance Voyage Famille Multirisque",
      "statutContrat": "Actif",
      "debutCouverture": "19/12/2026",
      "finCouverture": "02/01/2027",
      "formule": "Standard",
      "dateModification": "",
      "anciennesDatesCouverture": "",
      "nouvellesDatesCouverture": "",
      "dateAnnulation": "",
      "motifAnnulation": "",
      "dateRetractation": "",
      "codeActivationConcerne": "",
      "dateEnvoiCode": "",
      "expirationCode": "",
      "typeDemande": "",
      "dureeMaximaleParVoyage": "",
      "identifiantNotification": "",
      "numeroEnvoi": "",
      "nombreBeneficiaires": "4 (2 adultes, 2 mineurs)"
    },
    "travelers": [
      {
        "civilite": "Madame",
        "nom": "GARCIA",
        "prenom": "Laura",
        "dateNaissance": "14/03/1986",
        "email": "laura.garcia@example.com",
        "telephone": "+33 6 00 00 00 05",
        "paysResidence": "France",
        "languePreferee": "Fran\u00e7ais",
        "role": "Souscripteur",
        "identifiantBeneficiaire": "BEN-00150005-1"
      },
      {
        "civilite": "Monsieur",
        "nom": "GARCIA",
        "prenom": "Daniel",
        "dateNaissance": "09/08/1984",
        "email": "daniel.garcia@example.com",
        "telephone": "+33 6 00 00 00 15",
        "paysResidence": "France",
        "languePreferee": "Fran\u00e7ais",
        "role": "Conjoint",
        "identifiantBeneficiaire": "BEN-00150005-2"
      },
      {
        "civilite": "Mademoiselle",
        "nom": "GARCIA",
        "prenom": "In\u00e8s",
        "dateNaissance": "21/05/2017",
        "email": "Non communiqu\u00e9 (mineure)",
        "telephone": "Non communiqu\u00e9",
        "paysResidence": "France",
        "languePreferee": "Fran\u00e7ais",
        "role": "Enfant",
        "identifiantBeneficiaire": "BEN-00150005-3"
      },
      {
        "civilite": "Monsieur",
        "nom": "GARCIA",
        "prenom": "Lucas",
        "dateNaissance": "02/10/2020",
        "email": "Non communiqu\u00e9 (mineur)",
        "telephone": "Non communiqu\u00e9",
        "paysResidence": "France",
        "languePreferee": "Fran\u00e7ais",
        "role": "Enfant",
        "identifiantBeneficiaire": "BEN-00150005-4"
      }
    ],
    "trip": {
      "destination": "\u00c9tats-Unis",
      "villeArrivee": "Orlando",
      "dateDepart": "19/12/2026",
      "dateRetour": "02/01/2027",
      "nombreVoyageurs": "4",
      "agenceDistributrice": "Agence Voyage D\u00e9mo",
      "referenceReservation": "VOY-460105"
    },
    "mybakup": {
      "accesInclus": "Oui",
      "fraisAcces": "0 \u20ac",
      "paiementConsultations": "Selon les conditions contractuelles",
      "activationAutomatique": "Oui (hypoth\u00e8se de test)",
      "invitationVoyageur": "Oui (hypoth\u00e8se de test)"
    }
  },
  {
    "id": "06",
    "filename": "Assurever_Doc_06_Email_manquant.docx",
    "docTitle": "Document d\u2019assurance n\u00b0 06 : Adresse e-mail manquante",
    "caseTested": "Adresse e-mail manquante : mise en attente et gestion d\u2019erreur.",
    "expectedResult": "\u2022 Le contrat est enregistr\u00e9 mais l\u2019invitation n\u2019est pas envoy\u00e9e. \u2022 Le dossier passe en statut \u00ab en attente d\u2019e-mail \u00bb ; aucun code n\u2019est diffus\u00e9. \u2022 Une demande de compl\u00e9ment est adress\u00e9e \u00e0 Assurever ; l\u2019envoi reprend \u00e0 r\u00e9ception de l\u2019adresse.",
    "emailSubject": "[TEST] Nouvelle souscription Assurever \u2013 Activation MyBakup",
    "rawParagraphs": [
      "Document d\u2019assurance n\u00b0 06 : Adresse e-mail manquante",
      "Adresse e-mail manquante : mise en attente et gestion d\u2019erreur.",
      "\u2022 Le contrat est enregistr\u00e9 mais l\u2019invitation n\u2019est pas envoy\u00e9e. \u2022 Le dossier passe en statut \u00ab en attente d\u2019e-mail \u00bb ; aucun code n\u2019est diffus\u00e9. \u2022 Une demande de compl\u00e9ment est adress\u00e9e \u00e0 Assurever ; l\u2019envoi reprend \u00e0 r\u00e9ception de l\u2019adresse."
    ],
    "contract": {
      "partenaire": "ASSUREVER",
      "referenceContrat": "ASV-2026-00150006",
      "referenceDossier": "DOS-2026-790006",
      "dateSouscription": "09/11/2026",
      "produitAssurance": "Assurance Voyage Multirisque",
      "statutContrat": "Actif",
      "debutCouverture": "08/01/2027",
      "finCouverture": "22/01/2027",
      "formule": "Standard",
      "dateModification": "",
      "anciennesDatesCouverture": "",
      "nouvellesDatesCouverture": "",
      "dateAnnulation": "",
      "motifAnnulation": "",
      "dateRetractation": "",
      "codeActivationConcerne": "",
      "dateEnvoiCode": "",
      "expirationCode": "",
      "typeDemande": "",
      "dureeMaximaleParVoyage": "",
      "identifiantNotification": "",
      "numeroEnvoi": "",
      "nombreBeneficiaires": "1"
    },
    "travelers": [
      {
        "civilite": "Monsieur",
        "nom": "ROUX",
        "prenom": "Antoine",
        "dateNaissance": "11/06/1990",
        "email": "(non renseign\u00e9)",
        "telephone": "+33 6 00 00 00 06",
        "paysResidence": "France",
        "languePreferee": "Fran\u00e7ais",
        "role": "Souscripteur principal",
        "identifiantBeneficiaire": "BEN-150006-1"
      }
    ],
    "trip": {
      "destination": "Australie",
      "villeArrivee": "Sydney",
      "dateDepart": "08/01/2027",
      "dateRetour": "22/01/2027",
      "nombreVoyageurs": "1",
      "agenceDistributrice": "Agence Voyage D\u00e9mo",
      "referenceReservation": "VOY-460106"
    },
    "mybakup": {
      "accesInclus": "Oui",
      "fraisAcces": "0 \u20ac",
      "paiementConsultations": "Selon les conditions contractuelles",
      "activationAutomatique": "Oui (hypoth\u00e8se de test)",
      "invitationVoyageur": "Oui (hypoth\u00e8se de test)"
    }
  },
  {
    "id": "07",
    "filename": "Assurever_Doc_07_Email_errone.docx",
    "docTitle": "Document d\u2019assurance n\u00b0 07 : Adresse e-mail erron\u00e9e",
    "caseTested": "Adresse e-mail erron\u00e9e : d\u00e9tection du format invalide et gestion d\u2019erreur.",
    "expectedResult": "\u2022 Rejet de l\u2019adresse par le contr\u00f4le de format (double \u00ab @ \u00bb, espace) avant tout envoi. \u2022 Dossier en attente, aucun code envoy\u00e9 \u00e0 une adresse invalide. \u2022 Demande de correction \u00e0 Assurever, puis reprise du parcours.",
    "emailSubject": "[TEST] Nouvelle souscription Assurever \u2013 Activation MyBakup",
    "rawParagraphs": [
      "Document d\u2019assurance n\u00b0 07 : Adresse e-mail erron\u00e9e",
      "Adresse e-mail erron\u00e9e : d\u00e9tection du format invalide et gestion d\u2019erreur.",
      "\u2022 Rejet de l\u2019adresse par le contr\u00f4le de format (double \u00ab @ \u00bb, espace) avant tout envoi. \u2022 Dossier en attente, aucun code envoy\u00e9 \u00e0 une adresse invalide. \u2022 Demande de correction \u00e0 Assurever, puis reprise du parcours."
    ],
    "contract": {
      "partenaire": "ASSUREVER",
      "referenceContrat": "ASV-2026-00150007",
      "referenceDossier": "DOS-2026-790007",
      "dateSouscription": "10/11/2026",
      "produitAssurance": "Assurance Voyage Multirisque",
      "statutContrat": "Actif",
      "debutCouverture": "27/12/2026",
      "finCouverture": "05/01/2027",
      "formule": "Standard",
      "dateModification": "",
      "anciennesDatesCouverture": "",
      "nouvellesDatesCouverture": "",
      "dateAnnulation": "",
      "motifAnnulation": "",
      "dateRetractation": "",
      "codeActivationConcerne": "",
      "dateEnvoiCode": "",
      "expirationCode": "",
      "typeDemande": "",
      "dureeMaximaleParVoyage": "",
      "identifiantNotification": "",
      "numeroEnvoi": "",
      "nombreBeneficiaires": "1"
    },
    "travelers": [
      {
        "civilite": "Madame",
        "nom": "FABRE",
        "prenom": "Emma",
        "dateNaissance": "28/01/1994",
        "email": "emma.fabre@@example .com",
        "telephone": "+33 6 00 00 00 07",
        "paysResidence": "France",
        "languePreferee": "Fran\u00e7ais",
        "role": "Souscripteur principal",
        "identifiantBeneficiaire": "BEN-150007-1"
      }
    ],
    "trip": {
      "destination": "Maroc",
      "villeArrivee": "Marrakech",
      "dateDepart": "27/12/2026",
      "dateRetour": "05/01/2027",
      "nombreVoyageurs": "1",
      "agenceDistributrice": "Agence Voyage D\u00e9mo",
      "referenceReservation": "VOY-460107"
    },
    "mybakup": {
      "accesInclus": "Oui",
      "fraisAcces": "0 \u20ac",
      "paiementConsultations": "Selon les conditions contractuelles",
      "activationAutomatique": "Oui (hypoth\u00e8se de test)",
      "invitationVoyageur": "Oui (hypoth\u00e8se de test)"
    }
  },
  {
    "id": "08",
    "filename": "Assurever_Doc_08_Contrat_annuel_multi_voyages.docx",
    "docTitle": "Document d\u2019assurance n\u00b0 08 : Contrat annuel multi-voyages",
    "caseTested": "Contrat sur 12 mois couvrant plusieurs s\u00e9jours : dur\u00e9e d\u2019acc\u00e8s longue et code \u00e0 dur\u00e9e de vie adapt\u00e9e.",
    "expectedResult": "\u2022 Acc\u00e8s MyBakup valable du 01/01/2027 au 31/12/2027, sans lien avec un voyage unique. \u2022 Code d\u2019activation \u00e0 dur\u00e9e limit\u00e9e (le d\u00e9lai pour l\u2019utiliser) distinct de la dur\u00e9e de l\u2019acc\u00e8s. \u2022 Pas de destination ni de dates de voyage uniques \u00e0 contr\u00f4ler.",
    "emailSubject": "[TEST] Nouvelle souscription annuelle Assurever \u2013 Activation MyBakup",
    "rawParagraphs": [
      "Document d\u2019assurance n\u00b0 08 : Contrat annuel multi-voyages",
      "Contrat sur 12 mois couvrant plusieurs s\u00e9jours : dur\u00e9e d\u2019acc\u00e8s longue et code \u00e0 dur\u00e9e de vie adapt\u00e9e.",
      "\u2022 Acc\u00e8s MyBakup valable du 01/01/2027 au 31/12/2027, sans lien avec un voyage unique. \u2022 Code d\u2019activation \u00e0 dur\u00e9e limit\u00e9e (le d\u00e9lai pour l\u2019utiliser) distinct de la dur\u00e9e de l\u2019acc\u00e8s. \u2022 Pas de destination ni de dates de voyage uniques \u00e0 contr\u00f4ler."
    ],
    "contract": {
      "partenaire": "ASSUREVER",
      "referenceContrat": "ASV-2026-00150008",
      "referenceDossier": "DOS-2026-790008",
      "dateSouscription": "12/11/2026",
      "produitAssurance": "Assurance Voyage Annuelle Multi-Voyages",
      "statutContrat": "Actif",
      "debutCouverture": "01/01/2027",
      "finCouverture": "31/12/2027",
      "formule": "Standard",
      "dateModification": "",
      "anciennesDatesCouverture": "",
      "nouvellesDatesCouverture": "",
      "dateAnnulation": "",
      "motifAnnulation": "",
      "dateRetractation": "",
      "codeActivationConcerne": "",
      "dateEnvoiCode": "",
      "expirationCode": "",
      "typeDemande": "",
      "dureeMaximaleParVoyage": "90 jours",
      "identifiantNotification": "",
      "numeroEnvoi": "",
      "nombreBeneficiaires": "1"
    },
    "travelers": [
      {
        "civilite": "Monsieur",
        "nom": "MOREAU",
        "prenom": "Hugo",
        "dateNaissance": "19/12/1987",
        "email": "hugo.moreau@example.com",
        "telephone": "+33 6 00 00 00 08",
        "paysResidence": "France",
        "languePreferee": "Fran\u00e7ais",
        "role": "Souscripteur principal",
        "identifiantBeneficiaire": "BEN-150008-1"
      }
    ],
    "trip": {
      "destination": "Monde entier (hors \u00c9tats-Unis et Canada)",
      "villeArrivee": "Non applicable",
      "dateDepart": "Non applicable (contrat annuel)",
      "dateRetour": "Non applicable (contrat annuel)",
      "nombreVoyageurs": "1",
      "agenceDistributrice": "Agence Voyage D\u00e9mo",
      "referenceReservation": "Non applicable"
    },
    "mybakup": {
      "accesInclus": "Oui",
      "fraisAcces": "0 \u20ac",
      "paiementConsultations": "Selon les conditions contractuelles",
      "activationAutomatique": "Oui (hypoth\u00e8se de test)",
      "invitationVoyageur": "Oui (hypoth\u00e8se de test)"
    }
  },
  {
    "id": "09",
    "filename": "Assurever_Doc_09_Code_expire_renouvellement.docx",
    "docTitle": "Document d\u2019assurance n\u00b0 09 : Code expir\u00e9 : demande de renouvellement",
    "caseTested": "Code expir\u00e9 ou d\u00e9j\u00e0 utilis\u00e9 : refus et proc\u00e9dure de renouvellement s\u00e9curis\u00e9e.",
    "expectedResult": "\u2022 Le code MBK-100245 est refus\u00e9 (expir\u00e9 le 20/11/2026). \u2022 Avant toute r\u00e9\u00e9mission : v\u00e9rification que le contrat est toujours actif et que la demande vient de l\u2019assur\u00e9. \u2022 Nouveau code unique ; l\u2019ancien code est invalid\u00e9 d\u00e9finitivement.",
    "emailSubject": "[TEST] Demande de renouvellement du code d\u2019activation \u2013 ASV-2026-00150009",
    "rawParagraphs": [
      "Document d\u2019assurance n\u00b0 09 : Code expir\u00e9 : demande de renouvellement",
      "Code expir\u00e9 ou d\u00e9j\u00e0 utilis\u00e9 : refus et proc\u00e9dure de renouvellement s\u00e9curis\u00e9e.",
      "\u2022 Le code MBK-100245 est refus\u00e9 (expir\u00e9 le 20/11/2026). \u2022 Avant toute r\u00e9\u00e9mission : v\u00e9rification que le contrat est toujours actif et que la demande vient de l\u2019assur\u00e9. \u2022 Nouveau code unique ; l\u2019ancien code est invalid\u00e9 d\u00e9finitivement."
    ],
    "contract": {
      "partenaire": "ASSUREVER",
      "referenceContrat": "ASV-2026-00150009",
      "referenceDossier": "DOS-2026-790009",
      "dateSouscription": "03/11/2026",
      "produitAssurance": "Assurance Voyage Multirisque",
      "statutContrat": "Actif",
      "debutCouverture": "01/12/2026",
      "finCouverture": "15/12/2026",
      "formule": "Standard",
      "dateModification": "",
      "anciennesDatesCouverture": "",
      "nouvellesDatesCouverture": "",
      "dateAnnulation": "",
      "motifAnnulation": "",
      "dateRetractation": "",
      "codeActivationConcerne": "MBK-100245 (d\u00e9mo)",
      "dateEnvoiCode": "04/11/2026",
      "expirationCode": "20/11/2026",
      "typeDemande": "Renouvellement du code",
      "dureeMaximaleParVoyage": "",
      "identifiantNotification": "",
      "numeroEnvoi": "",
      "nombreBeneficiaires": "1"
    },
    "travelers": [
      {
        "civilite": "Madame",
        "nom": "GIRARD",
        "prenom": "L\u00e9a",
        "dateNaissance": "07/04/1996",
        "email": "lea.girard@example.com",
        "telephone": "+33 6 00 00 00 09",
        "paysResidence": "France",
        "languePreferee": "Fran\u00e7ais",
        "role": "Souscripteur principal",
        "identifiantBeneficiaire": "BEN-150009-1"
      }
    ],
    "trip": {
      "destination": "Portugal",
      "villeArrivee": "Lisbonne",
      "dateDepart": "01/12/2026",
      "dateRetour": "15/12/2026",
      "nombreVoyageurs": "1",
      "agenceDistributrice": "Agence Voyage D\u00e9mo",
      "referenceReservation": "VOY-460109"
    },
    "mybakup": {
      "accesInclus": "Oui",
      "fraisAcces": "0 \u20ac",
      "paiementConsultations": "Selon les conditions contractuelles",
      "activationAutomatique": "Oui (hypoth\u00e8se de test)",
      "invitationVoyageur": "Oui (hypoth\u00e8se de test)"
    }
  },
  {
    "id": "10",
    "filename": "Assurever_Doc_10_Voyage_affaires_premium.docx",
    "docTitle": "Document d\u2019assurance n\u00b0 10 : Formule Premium : voyage d\u2019affaires",
    "caseTested": "Formule diff\u00e9rente : droits MyBakup \u00e9tendus et accompagnement renforc\u00e9 selon le produit.",
    "expectedResult": "\u2022 Rattachement du contrat \u00e0 la formule Premium et \u00e0 ses droits associ\u00e9s. \u2022 Prise en compte du paiement des consultations selon la formule. \u2022 Envoi de l\u2019invitation en fran\u00e7ais, langue pr\u00e9f\u00e9r\u00e9e de l\u2019assur\u00e9.",
    "emailSubject": "[TEST] Nouvelle souscription Assurever Premium \u2013 Activation MyBakup",
    "rawParagraphs": [
      "Document d\u2019assurance n\u00b0 10 : Formule Premium : voyage d\u2019affaires",
      "Formule diff\u00e9rente : droits MyBakup \u00e9tendus et accompagnement renforc\u00e9 selon le produit.",
      "\u2022 Rattachement du contrat \u00e0 la formule Premium et \u00e0 ses droits associ\u00e9s. \u2022 Prise en compte du paiement des consultations selon la formule. \u2022 Envoi de l\u2019invitation en fran\u00e7ais, langue pr\u00e9f\u00e9r\u00e9e de l\u2019assur\u00e9."
    ],
    "contract": {
      "partenaire": "ASSUREVER",
      "referenceContrat": "ASV-2026-00150010",
      "referenceDossier": "DOS-2026-790010",
      "dateSouscription": "13/11/2026",
      "produitAssurance": "Assurance Voyage Affaires Premium",
      "statutContrat": "Actif",
      "debutCouverture": "11/01/2027",
      "finCouverture": "24/01/2027",
      "formule": "Premium (accompagnement renforc\u00e9)",
      "dateModification": "",
      "anciennesDatesCouverture": "",
      "nouvellesDatesCouverture": "",
      "dateAnnulation": "",
      "motifAnnulation": "",
      "dateRetractation": "",
      "codeActivationConcerne": "",
      "dateEnvoiCode": "",
      "expirationCode": "",
      "typeDemande": "",
      "dureeMaximaleParVoyage": "",
      "identifiantNotification": "",
      "numeroEnvoi": "",
      "nombreBeneficiaires": "1"
    },
    "travelers": [
      {
        "civilite": "Monsieur",
        "nom": "LAMBERT",
        "prenom": "Pierre",
        "dateNaissance": "25/08/1980",
        "email": "pierre.lambert@example.com",
        "telephone": "+33 6 00 00 00 10",
        "paysResidence": "France",
        "languePreferee": "Fran\u00e7ais",
        "role": "Souscripteur principal",
        "identifiantBeneficiaire": "BEN-150010-1"
      }
    ],
    "trip": {
      "destination": "Canada",
      "villeArrivee": "Montr\u00e9al",
      "dateDepart": "11/01/2027",
      "dateRetour": "24/01/2027",
      "nombreVoyageurs": "1",
      "agenceDistributrice": "Agence Voyage D\u00e9mo \u2013 P\u00f4le Entreprises",
      "referenceReservation": "VOY-460110"
    },
    "mybakup": {
      "accesInclus": "Oui",
      "fraisAcces": "0 \u20ac",
      "paiementConsultations": "Selon les conditions contractuelles",
      "activationAutomatique": "Oui (hypoth\u00e8se de test)",
      "invitationVoyageur": "Oui (hypoth\u00e8se de test)"
    }
  },
  {
    "id": "11",
    "filename": "Assurever_Doc_11_Retractation_dans_le_delai.docx",
    "docTitle": "Document d\u2019assurance n\u00b0 11 : R\u00e9tractation dans le d\u00e9lai l\u00e9gal",
    "caseTested": "R\u00e9tractation : r\u00e9siliation du contrat apr\u00e8s l\u2019envoi du code, avant tout usage.",
    "expectedResult": "\u2022 Passage du dossier au statut \u00ab r\u00e9sili\u00e9 (r\u00e9tractation) \u00bb. \u2022 Invalidation du code d\u00e9j\u00e0 envoy\u00e9 mais non utilis\u00e9. \u2022 Aucune facturation de l\u2019acc\u00e8s ; journalisation de la r\u00e9vocation.",
    "emailSubject": "[TEST] R\u00e9tractation de souscription Assurever \u2013 R\u00e9vocation MyBakup",
    "rawParagraphs": [
      "Document d\u2019assurance n\u00b0 11 : R\u00e9tractation dans le d\u00e9lai l\u00e9gal",
      "R\u00e9tractation : r\u00e9siliation du contrat apr\u00e8s l\u2019envoi du code, avant tout usage.",
      "\u2022 Passage du dossier au statut \u00ab r\u00e9sili\u00e9 (r\u00e9tractation) \u00bb. \u2022 Invalidation du code d\u00e9j\u00e0 envoy\u00e9 mais non utilis\u00e9. \u2022 Aucune facturation de l\u2019acc\u00e8s ; journalisation de la r\u00e9vocation."
    ],
    "contract": {
      "partenaire": "ASSUREVER",
      "referenceContrat": "ASV-2026-00150011",
      "referenceDossier": "DOS-2026-790011",
      "dateSouscription": "14/11/2026",
      "produitAssurance": "Assurance Voyage Multirisque",
      "statutContrat": "R\u00e9sili\u00e9 (r\u00e9tractation)",
      "debutCouverture": "28/12/2026",
      "finCouverture": "11/01/2027",
      "formule": "Standard",
      "dateModification": "",
      "anciennesDatesCouverture": "",
      "nouvellesDatesCouverture": "",
      "dateAnnulation": "",
      "motifAnnulation": "",
      "dateRetractation": "19/11/2026",
      "codeActivationConcerne": "MBK-200311 (d\u00e9mo, non utilis\u00e9)",
      "dateEnvoiCode": "",
      "expirationCode": "",
      "typeDemande": "",
      "dureeMaximaleParVoyage": "",
      "identifiantNotification": "",
      "numeroEnvoi": "",
      "nombreBeneficiaires": "1"
    },
    "travelers": [
      {
        "civilite": "Madame",
        "nom": "FOURNIER",
        "prenom": "Manon",
        "dateNaissance": "13/02/1992",
        "email": "manon.fournier@example.com",
        "telephone": "+33 6 00 00 00 11",
        "paysResidence": "France",
        "languePreferee": "Fran\u00e7ais",
        "role": "Souscripteur principal",
        "identifiantBeneficiaire": "BEN-150011-1"
      }
    ],
    "trip": {
      "destination": "Islande",
      "villeArrivee": "Reykjavik",
      "dateDepart": "28/12/2026",
      "dateRetour": "11/01/2027",
      "nombreVoyageurs": "1",
      "agenceDistributrice": "Agence Voyage D\u00e9mo",
      "referenceReservation": "VOY-460111"
    },
    "mybakup": {
      "accesInclus": "Non (acc\u00e8s \u00e0 r\u00e9voquer)",
      "fraisAcces": "0 \u20ac",
      "paiementConsultations": "Selon les conditions contractuelles",
      "activationAutomatique": "Non applicable",
      "invitationVoyageur": "Non"
    }
  },
  {
    "id": "12",
    "filename": "Assurever_Doc_12_Caracteres_speciaux.docx",
    "docTitle": "Document d\u2019assurance n\u00b0 12 : Noms compos\u00e9s et caract\u00e8res sp\u00e9ciaux",
    "caseTested": "Encodage et normalisation : accents, tirets, apostrophes, majuscules et adresse e-mail avec \u00ab + \u00bb.",
    "expectedResult": "\u2022 Conservation exacte des accents et signes (\u00c9, \u00ef, \u2019, -) dans le dossier et dans l\u2019invitation. \u2022 Adresse avec \u00ab + \u00bb accept\u00e9e comme valide. \u2022 Aucun doublon cr\u00e9\u00e9 si le m\u00eame assur\u00e9 arrive avec une orthographe l\u00e9g\u00e8rement diff\u00e9rente (\u00e0 d\u00e9finir).",
    "emailSubject": "[TEST] Nouvelle souscription Assurever \u2013 Activation MyBakup",
    "rawParagraphs": [
      "Document d\u2019assurance n\u00b0 12 : Noms compos\u00e9s et caract\u00e8res sp\u00e9ciaux",
      "Encodage et normalisation : accents, tirets, apostrophes, majuscules et adresse e-mail avec \u00ab + \u00bb.",
      "\u2022 Conservation exacte des accents et signes (\u00c9, \u00ef, \u2019, -) dans le dossier et dans l\u2019invitation. \u2022 Adresse avec \u00ab + \u00bb accept\u00e9e comme valide. \u2022 Aucun doublon cr\u00e9\u00e9 si le m\u00eame assur\u00e9 arrive avec une orthographe l\u00e9g\u00e8rement diff\u00e9rente (\u00e0 d\u00e9finir)."
    ],
    "contract": {
      "partenaire": "ASSUREVER",
      "referenceContrat": "ASV-2026-00150012",
      "referenceDossier": "DOS-2026-790012",
      "dateSouscription": "16/11/2026",
      "produitAssurance": "Assurance Voyage Multirisque",
      "statutContrat": "Actif",
      "debutCouverture": "14/01/2027",
      "finCouverture": "28/01/2027",
      "formule": "Standard",
      "dateModification": "",
      "anciennesDatesCouverture": "",
      "nouvellesDatesCouverture": "",
      "dateAnnulation": "",
      "motifAnnulation": "",
      "dateRetractation": "",
      "codeActivationConcerne": "",
      "dateEnvoiCode": "",
      "expirationCode": "",
      "typeDemande": "",
      "dureeMaximaleParVoyage": "",
      "identifiantNotification": "",
      "numeroEnvoi": "",
      "nombreBeneficiaires": "1"
    },
    "travelers": [
      {
        "civilite": "Madame",
        "nom": "LE GALL-D\u2019\u00c9TIENNE",
        "prenom": "Zo\u00eb-M\u00e9lanie",
        "dateNaissance": "01/09/1989",
        "email": "zoe.legall+voyage@example.com",
        "telephone": "+33 6 00 00 00 12",
        "paysResidence": "France",
        "languePreferee": "Fran\u00e7ais",
        "role": "Souscripteur principal",
        "identifiantBeneficiaire": "BEN-150012-1"
      }
    ],
    "trip": {
      "destination": "Cor\u00e9e du Sud",
      "villeArrivee": "S\u00e9oul",
      "dateDepart": "14/01/2027",
      "dateRetour": "28/01/2027",
      "nombreVoyageurs": "1",
      "agenceDistributrice": "Agence Voyage D\u00e9mo",
      "referenceReservation": "VOY-460112"
    },
    "mybakup": {
      "accesInclus": "Oui",
      "fraisAcces": "0 \u20ac",
      "paiementConsultations": "Selon les conditions contractuelles",
      "activationAutomatique": "Oui (hypoth\u00e8se de test)",
      "invitationVoyageur": "Oui (hypoth\u00e8se de test)"
    }
  },
  {
    "id": "13",
    "filename": "test_sample.pdf",
    "docTitle": "test_sample.pdf",
    "caseTested": "Validation de l'extraction sur nouveau document PDF.",
    "expectedResult": "Ingestion correcte du PDF et insertion Excel et SQL.",
    "emailSubject": "",
    "rawParagraphs": [
      "test_sample.pdf",
      "Validation de l'extraction sur nouveau document PDF.",
      "Ingestion correcte du PDF et insertion Excel et SQL."
    ],
    "contract": {
      "partenaire": "ASSUREVER",
      "referenceContrat": "ASV-2026-00150013",
      "referenceDossier": "DOS-2026-790013",
      "dateSouscription": "23/11/2026",
      "produitAssurance": "",
      "statutContrat": "Actif",
      "debutCouverture": "15/01/2027",
      "finCouverture": "30/01/2027",
      "formule": "Standard",
      "dateModification": "",
      "anciennesDatesCouverture": "",
      "nouvellesDatesCouverture": "",
      "dateAnnulation": "",
      "motifAnnulation": "",
      "dateRetractation": "",
      "codeActivationConcerne": "",
      "dateEnvoiCode": "",
      "expirationCode": "",
      "typeDemande": "",
      "dureeMaximaleParVoyage": "",
      "identifiantNotification": "",
      "numeroEnvoi": "",
      "nombreBeneficiaires": "1"
    },
    "travelers": [
      {
        "civilite": "Monsieur",
        "nom": "MARTIN",
        "prenom": "Thomas",
        "dateNaissance": "12/06/1988",
        "email": "thomas.martin@example.com",
        "telephone": "+33 6 12 34 56 78",
        "paysResidence": "France",
        "languePreferee": "Fran\u00e7ais",
        "role": "Souscripteur principal",
        "identifiantBeneficiaire": "BEN-150013-1"
      }
    ],
    "trip": {
      "destination": "Japon",
      "villeArrivee": "",
      "dateDepart": "15/01/2027",
      "dateRetour": "30/01/2027",
      "nombreVoyageurs": "1",
      "agenceDistributrice": "Agence Voyage D\u00e9mo",
      "referenceReservation": "VOY-460113"
    },
    "mybakup": {
      "accesInclus": "Oui",
      "fraisAcces": "0 \u20ac",
      "paiementConsultations": "Selon les conditions contractuelles",
      "activationAutomatique": "Oui",
      "invitationVoyageur": "Oui"
    }
  }
];
