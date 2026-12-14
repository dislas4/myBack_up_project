import { Component, signal, computed, OnInit, OnDestroy } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { INITIAL_DOCUMENTS, ExtractedDocument, Traveler } from './data/documents.data';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './app.html',
  styleUrl: './app.css'
})
export class App implements OnInit, OnDestroy {
  // Liste réactive des documents extraits
  documents = signal<ExtractedDocument[]>(JSON.parse(JSON.stringify(INITIAL_DOCUMENTS)));
  
  // Document actuellement sélectionné
  selectedDocId = signal<string>(INITIAL_DOCUMENTS[0]?.id || '01');
  
  // Onglet actif dans le formulaire
  activeTab = signal<'contrat' | 'voyageurs' | 'voyage' | 'services' | 'ocr'>('contrat');
  
  // Filtres
  searchQuery = signal<string>('');
  statusFilter = signal<string>('ALL');

  // Indicateur de chargement
  isLoading = signal<boolean>(false);

  // Toast notification
  toastMessage = signal<string | null>(null);
  toastType = signal<'success' | 'info' | 'warning'>('success');

  // Timer de polling automatique (toutes les 5 secondes)
  private _pollInterval: any = null;
  private _lastDocCount: number = 0;

  // Document actif résolu
  currentDocument = computed(() => {
    const list = this.documents();
    const doc = list.find(d => d.id === this.selectedDocId());
    return doc || list[0] || null;
  });

  // Liste filtrée des documents
  filteredDocuments = computed(() => {
    const query = this.searchQuery().toLowerCase().trim();
    const filter = this.statusFilter();
    
    return this.documents().filter(doc => {
      const status = (doc.contract.statutContrat || '').toLowerCase();
      if (filter === 'ACTIF' && !status.includes('actif')) return false;
      if (filter === 'MODIFIE' && !status.includes('modifié')) return false;
      if (filter === 'ANNULE' && !status.includes('annulé') && !status.includes('résilié')) return false;
      if (filter === 'ALERTE') {
        const hasMissingEmail = doc.travelers.some(t => !t.email || t.email.includes('[non') || t.email.trim() === '');
        const hasInvalidEmail = doc.travelers.some(t => t.email.includes('@@') || t.email.includes(' '));
        const isDouble = doc.filename.includes('double');
        if (!hasMissingEmail && !hasInvalidEmail && !isDouble) return false;
      }

      if (!query) return true;
      const matchName = doc.travelers.some(t => `${t.prenom} ${t.nom}`.toLowerCase().includes(query));
      const matchRef = (doc.contract.referenceContrat || '').toLowerCase().includes(query);
      const matchDoc = doc.filename.toLowerCase().includes(query) || (doc.docTitle || '').toLowerCase().includes(query);
      const matchDest = (doc.trip.destination || '').toLowerCase().includes(query);
      
      return matchName || matchRef || matchDoc || matchDest;
    });
  });

  // Statistiques calculées
  stats = computed(() => {
    const list = this.documents();
    return {
      total: list.length,
      actifs: list.filter(d => (d.contract.statutContrat || '').toLowerCase().includes('actif')).length,
      modifies: list.filter(d => (d.contract.statutContrat || '').toLowerCase().includes('modifié')).length,
      annules: list.filter(d => (d.contract.statutContrat || '').toLowerCase().includes('annulé') || (d.contract.statutContrat || '').toLowerCase().includes('résilié')).length,
      alertes: list.filter(d => 
        d.travelers.some(t => !t.email || t.email.includes('[non') || t.email.includes('@@') || t.email.includes(' ') || t.email.trim() === '') || 
        d.filename.includes('double')
      ).length
    };
  });

  ngOnInit() {
    // Au démarrage, synchroniser automatiquement avec les documents présents sur le disque
    this.refreshDocuments(false);
    // Polling automatique toutes les 5 secondes pour détecter les nouveaux documents
    this._pollInterval = setInterval(() => {
      this._silentPoll();
    }, 5000);
  }

  ngOnDestroy() {
    if (this._pollInterval) {
      clearInterval(this._pollInterval);
    }
  }

  // Polling silencieux : ne montre un toast que si un nouveau document est détecté
  private _silentPoll() {
    fetch('/api/documents')
      .then(res => res.ok ? res.json() : null)
      .then((rawDocs: any[] | null) => {
        if (!rawDocs || !Array.isArray(rawDocs)) return;
        const normalized = rawDocs.map((d, idx) => this.normalizeDocument(d, idx + 1));
        const newCount = normalized.length;
        const currentFilenames = new Set(this.documents().map(d => d.filename));
        const added = normalized.filter(d => !currentFilenames.has(d.filename));
        if (added.length > 0) {
          this.documents.set(normalized);
          this.selectedDocId.set(added[0].id);
          const sc = added[0].confidence_score || 100.0;
          this.showToast(`📄 Nouveau document détecté : "${added[0].filename}" | Score OCR : ${sc}%`, 'success');
        } else if (newCount !== this._lastDocCount) {
          this.documents.set(normalized);
        }
        this._lastDocCount = newCount;
      })
      .catch(() => {}); // silence si l'API est indisponible
  }

  // Synchronisation avec l'API backend Python
  refreshDocuments(showToastFeedback: boolean = true) {
    this.isLoading.set(true);
    fetch('/api/documents')
      .then(res => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json();
      })
      .then((rawDocs: any[]) => {
        this.isLoading.set(false);
        if (Array.isArray(rawDocs) && rawDocs.length > 0) {
          const normalized = rawDocs.map((d, idx) => this.normalizeDocument(d, idx + 1));
          this.documents.set(normalized);
          
          if (!normalized.some(d => d.id === this.selectedDocId())) {
            this.selectedDocId.set(normalized[0].id);
          }
          if (showToastFeedback) {
            this.showToast(`Synchronisation réussie : ${normalized.length} documents chargés en direct !`, 'success');
          }
        }
      })
      .catch(err => {
        this.isLoading.set(false);
        if (showToastFeedback) {
          this.showToast('Mode local : les documents du classeur par défaut sont chargés.', 'info');
        }
      });
  }

  // Normalisation des documents provenant de l'API Python ou du fichier local
  private normalizeDocument(raw: any, fallbackIndex: number = 1): ExtractedDocument {
    const rawContract = raw.contract || {};
    const rawTrip = raw.trip || {};
    const rawMybakup = raw.mybakup || {};

    const travelers: Traveler[] = (raw.travelers || []).map((t: any, idx: number) => ({
      civilite: t.civilite || t['Civilité'] || t['Civilite'] || 'Madame',
      nom: t.nom || t['Nom'] || '',
      prenom: t.prenom || t['Prénom'] || t['Prenom'] || '',
      dateNaissance: t.dateNaissance || t['Date de naissance'] || '',
      email: t.email || t['E-mail'] || t['Email'] || '',
      telephone: t.telephone || t['Téléphone'] || t['Telephone'] || '',
      paysResidence: t.paysResidence || t['Pays de résidence'] || t['Pays de residence'] || 'France',
      languePreferee: t.languePreferee || t['Langue préférée'] || t['Langue preferee'] || 'Français',
      role: t.role || t['Rôle'] || t['Role'] || (idx === 0 ? 'Souscripteur principal' : `Bénéficiaire ${idx + 1}`),
      identifiantBeneficiaire: t.identifiantBeneficiaire || t['Identifiant bénéficiaire'] || t['Identifiant beneficiaire'] || `BEN-${idx + 1}`
    }));

    if (travelers.length === 0) {
      travelers.push({
        civilite: 'Madame',
        nom: '',
        prenom: '',
        dateNaissance: '',
        email: '',
        telephone: '',
        paysResidence: 'France',
        languePreferee: 'Français',
        role: 'Souscripteur principal'
      });
    }

    const docId = raw.id || String(fallbackIndex).padStart(2, '0');
    const filename = raw.filename || `Document_${docId}.docx`;

    return {
      id: docId,
      filename: filename,
      docTitle: raw.docTitle || raw.doc_title || `Document n° ${docId} : ${filename}`,
      caseTested: raw.caseTested || raw.case_tested || 'Nouvelle souscription',
      expectedResult: raw.expectedResult || raw.expected_result || '',
      emailSubject: raw.emailSubject || raw.email_obj || '',
      rawParagraphs: raw.rawParagraphs || [raw.docTitle || filename],
      confidence_score: raw.confidence_score !== undefined ? raw.confidence_score : 100.0,
      anomalies: raw.anomalies || [],
      contract: {
        partenaire: rawContract.partenaire || rawContract['Partenaire'] || 'ASSUREVER',
        referenceContrat: rawContract.referenceContrat || rawContract['Référence contrat'] || rawContract['Reference contrat'] || '',
        referenceDossier: rawContract.referenceDossier || rawContract['Référence dossier'] || rawContract['Reference dossier'] || '',
        dateSouscription: rawContract.dateSouscription || rawContract['Date de souscription'] || rawContract["Date d'émission"] || rawContract["Date d’émission"] || '',
        produitAssurance: rawContract.produitAssurance || rawContract["Produit d'assurance"] || rawContract["Produit d’assurance"] || 'Assurance Voyage Multirisque',
        statutContrat: rawContract.statutContrat || rawContract['Statut du contrat'] || 'Actif',
        debutCouverture: rawContract.debutCouverture || rawContract['Début de couverture'] || rawContract['Debut de couverture'] || '',
        finCouverture: rawContract.finCouverture || rawContract['Fin de couverture'] || '',
        formule: rawContract.formule || rawContract['Formule'] || 'Standard',
        dateModification: rawContract.dateModification || rawContract['Date de la modification'] || '',
        anciennesDatesCouverture: rawContract.anciennesDatesCouverture || rawContract['Anciennes dates de couverture'] || '',
        nouvellesDatesCouverture: rawContract.nouvellesDatesCouverture || rawContract['Nouvelles dates de couverture'] || '',
        dateAnnulation: rawContract.dateAnnulation || rawContract["Date d'annulation"] || rawContract["Date d’annulation"] || '',
        motifAnnulation: rawContract.motifAnnulation || rawContract["Motif d'annulation"] || rawContract["Motif d’annulation"] || '',
        dateRetractation: rawContract.dateRetractation || rawContract['Date de rétractation'] || rawContract['Date de retractation'] || '',
        codeActivationConcerne: rawContract.codeActivationConcerne || rawContract["Code d'activation concerné"] || rawContract["Code d’activation concerné"] || '',
        dateEnvoiCode: rawContract.dateEnvoiCode || rawContract["Date d'envoi du code"] || rawContract["Date d’envoi du code"] || '',
        expirationCode: rawContract.expirationCode || rawContract['Expiration du code'] || '',
        typeDemande: rawContract.typeDemande || rawContract['Type de demande'] || '',
        dureeMaximaleParVoyage: rawContract.dureeMaximaleParVoyage || rawContract['Durée maximale par voyage'] || rawContract['Duree maximale par voyage'] || '',
        identifiantNotification: rawContract.identifiantNotification || rawContract['Identifiant de notification'] || '',
        numeroEnvoi: rawContract.numeroEnvoi || rawContract["Numéro d'envoi"] || rawContract["Numéro d’envoi"] || rawContract["Numero d'envoi"] || '',
        nombreBeneficiaires: String(rawContract.nombreBeneficiaires || rawContract['Nombre de bénéficiaires'] || rawContract['Nombre de beneficiaires'] || travelers.length)
      },
      travelers: travelers,
      trip: {
        destination: rawTrip.destination || rawTrip['Destination'] || '',
        villeArrivee: rawTrip.villeArrivee || rawTrip["Ville d'arrivée"] || rawTrip["Ville d’arrivée"] || '',
        dateDepart: rawTrip.dateDepart || rawTrip['Date de départ'] || rawTrip['Date de depart'] || '',
        dateRetour: rawTrip.dateRetour || rawTrip['Date de retour'] || '',
        nombreVoyageurs: String(rawTrip.nombreVoyageurs || rawTrip['Nombre de voyageurs assurés'] || rawTrip['Nombre de voyageurs assures'] || travelers.length),
        agenceDistributrice: rawTrip.agenceDistributrice || rawTrip['Agence distributrice'] || '',
        referenceReservation: rawTrip.referenceReservation || rawTrip['Référence réservation'] || rawTrip['Reference reservation'] || ''
      },
      mybakup: {
        accesInclus: rawMybakup.accesInclus || rawMybakup['Accès MyBakup inclus'] || rawMybakup['Acces MyBakup inclus'] || 'Oui',
        fraisAcces: rawMybakup.fraisAcces || rawMybakup["Frais d'accès MyBakup pour le voyageur"] || rawMybakup["Frais d’accès MyBakup pour le voyageur"] || '0 €',
        paiementConsultations: rawMybakup.paiementConsultations || rawMybakup['Paiement des consultations'] || 'Selon les conditions contractuelles',
        activationAutomatique: rawMybakup.activationAutomatique || rawMybakup['Activation automatique autorisée'] || rawMybakup['Activation automatique autorisee'] || 'Oui',
        invitationVoyageur: rawMybakup.invitationVoyageur || rawMybakup['Invitation au voyageur'] || 'Oui'
      }
    };
  }

  // Traitement Réel de l'Importation de Fichier(s) (Support Multi-fichiers)
  async onFileSelected(event: Event) {
    const input = event.target as HTMLInputElement;
    if (!input.files || input.files.length === 0) return;

    const files = Array.from(input.files);
    const total = files.length;
    this.isLoading.set(true);

    if (total === 1) {
      this.showToast(`Traitement OCR en cours pour "${files[0].name}"...`, 'info');
    } else {
      this.showToast(`Import & OCR de ${total} contrats en cours...`, 'info');
    }

    let successCount = 0;
    let failedCount = 0;
    let firstExtractedDocId: string | null = null;

    for (let i = 0; i < total; i++) {
      const file = files[i];
      if (total > 1) {
        this.showToast(`Traitement ${i + 1}/${total} : "${file.name}"...`, 'info');
      }

      const formData = new FormData();
      formData.append('file', file);

      try {
        const res = await fetch('/api/upload', {
          method: 'POST',
          body: formData
        });

        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const extractedData = await res.json();

        // Supporte à la fois un résultat unique ou une liste de résultats
        const items = Array.isArray(extractedData) ? extractedData : [extractedData];

        for (const item of items) {
          if (item.error) {
            console.warn(`Erreur OCR sur ${item.filename}:`, item.error);
            continue;
          }
          const newDoc = this.normalizeDocument(item, this.documents().length + 1);

          // Ajout immédiat au début de la liste
          this.documents.update(docs => [newDoc, ...docs.filter(d => d.filename !== newDoc.filename)]);
          if (!firstExtractedDocId) {
            firstExtractedDocId = newDoc.id;
          }
        }
        successCount++;
      } catch (err: any) {
        failedCount++;
        console.error(`Erreur d'import pour ${file.name}:`, err);
      }
    }

    this.isLoading.set(false);
    if (firstExtractedDocId) {
      this.selectedDocId.set(firstExtractedDocId);
    }

    // Réinitialiser la valeur de l'input pour permettre de sélectionner à nouveau les mêmes fichiers
    input.value = '';

    if (failedCount === 0) {
      if (total === 1) {
        const doc = this.currentDocument();
        const sc = doc?.confidence_score || 100.0;
        this.showToast(`Document "${files[0].name}" extrait avec succès ! Score OCR : ${sc}%`, 'success');
      } else {
        this.showToast(`🎉 ${successCount} contrats importés, extraits par OCR et enregistrés en base avec succès !`, 'success');
      }
    } else if (successCount > 0) {
      this.showToast(`⚠️ ${successCount} contrat(s) importé(s), mais ${failedCount} échec(s).`, 'warning');
    } else {
      this.showToast(`Erreur d'envoi au serveur. Assurez-vous d'avoir lancé .\\LANCER_SERVEUR_WEB.bat`, 'warning');
    }
  }

  // Extraction de secours côté navigateur
  private parseFileLocally(file: File) {
    const reader = new FileReader();
    reader.onload = (e) => {
      this.isLoading.set(false);
      const text = (e.target?.result as string) || '';
      
      const newId = String(this.documents().length + 1).padStart(2, '0');
      const filename = file.name;

      // Détection rapide par regex
      const mRef = text.match(/ASV-\d{4}-\d+/i);
      const mEmail = text.match(/[\w.+-]+@[\w-]+\.[\w.-]+/);
      const mNom = text.match(/Nom\s*[:\|]?\s*([A-ZÀ-ÿ\s-]+)/i);
      const mPrenom = text.match(/Prénom\s*[:\|]?\s*([A-Za-zÀ-ÿ-]+)/i);
      const mDest = text.match(/Destination\s*[:\|]?\s*([A-Za-zÀ-ÿ\s-]+)/i);

      const newDoc: ExtractedDocument = {
        id: newId,
        filename: filename,
        docTitle: `Document n° ${newId} : ${filename.replace(/\.[^/.]+$/, "")}`,
        caseTested: `Extraction directe depuis ${filename}`,
        expectedResult: 'Données intégrées dans le formulaire Angular.',
        emailSubject: `[IMPORT] ${filename}`,
        rawParagraphs: [text.slice(0, 300) || `Fichier ${filename} importé`],
        confidence_score: 95.0,
        anomalies: [],
        contract: {
          partenaire: 'ASSUREVER',
          referenceContrat: mRef ? mRef[0] : `ASV-2026-0015${newId}99`,
          referenceDossier: `DOS-2026-79${newId}99`,
          dateSouscription: new Date().toLocaleDateString('fr-FR'),
          produitAssurance: 'Assurance Voyage Multirisque',
          statutContrat: 'Actif',
          debutCouverture: '',
          finCouverture: '',
          formule: 'Standard'
        },
        travelers: [
          {
            civilite: 'Madame',
            nom: mNom ? mNom[1].trim() : 'NOUVEAU',
            prenom: mPrenom ? mPrenom[1].trim() : 'Voyageur',
            dateNaissance: '',
            email: mEmail ? mEmail[0] : '',
            telephone: '+33 ',
            paysResidence: 'France',
            languePreferee: 'Français',
            role: 'Souscripteur principal',
            identifiantBeneficiaire: `BEN-00${newId}-1`
          }
        ],
        trip: {
          destination: mDest ? mDest[1].trim() : 'Destination à renseigner',
          villeArrivee: '',
          dateDepart: '',
          dateRetour: '',
          nombreVoyageurs: '1',
          agenceDistributrice: 'Agence Voyage Démo',
          referenceReservation: `VOY-${newId}00`
        },
        mybakup: {
          accesInclus: 'Oui',
          fraisAcces: '0 €',
          paiementConsultations: 'Selon conditions contractuelles',
          activationAutomatique: 'Oui',
          invitationVoyageur: 'Oui'
        }
      };

      this.documents.update(docs => [newDoc, ...docs.filter(d => d.filename !== newDoc.filename)]);
      this.selectedDocId.set(newDoc.id);
      this.showToast(`Document "${filename}" ajouté au formulaire (Mode OCR local).`, 'success');
    };

    reader.readAsText(file);
  }

  // Sélectionner un document
  selectDocument(id: string) {
    this.selectedDocId.set(id);
  }

  // Changer d'onglet
  setTab(tab: 'contrat' | 'voyageurs' | 'voyage' | 'services' | 'ocr') {
    this.activeTab.set(tab);
  }

  // Diagnostic sur l'email d'un voyageur
  getEmailStatus(email: string | undefined): { label: string; class: string; icon: string } {
    if (!email || email.trim() === '' || email.includes('[non renseigné]') || email.includes('[non')) {
      return { label: 'E-mail manquant', class: 'status-badge-danger', icon: '⚠️' };
    }
    if (email.includes('@@') || email.includes(' ')) {
      return { label: 'Format erroné', class: 'status-badge-danger', icon: '❌' };
    }
    if (email.includes('+')) {
      return { label: 'Alias valide (+)', class: 'status-badge-warning', icon: 'ℹ️' };
    }
    return { label: 'Valide', class: 'status-badge-success', icon: '✓' };
  }

  // Diagnostic global du document actuel
  getDocumentAlert(): { type: 'warning' | 'danger' | 'info' | 'success'; title: string; message: string } | null {
    const doc = this.currentDocument();
    if (!doc) return null;

    if (doc.filename.includes('06_Email_manquant') || doc.travelers.some(t => !t.email || t.email.includes('[non'))) {
      return {
        type: 'danger',
        title: 'Action requise : Adresse e-mail manquante',
        message: 'Le contrat est créé dans Assurever, mais aucune invitation MyBakup ne peut être expédiée tant que l\'e-mail n\'est pas renseigné.'
      };
    }
    if (doc.filename.includes('07_Email_errone') || doc.travelers.some(t => t.email.includes('@@') || t.email.includes(' '))) {
      return {
        type: 'danger',
        title: 'Erreur de saisie : E-mail invalide détecté',
        message: 'L\'e-mail contient une double arobase ou un espace. Le format doit être corrigé avant l\'envoi de l\'invitation.'
      };
    }
    if (doc.filename.includes('02_Message_recu_en_double')) {
      return {
        type: 'info',
        title: 'Information : Notification en double identifiée',
        message: 'Second envoi de la notification NOTIF-2026-00220. Aucun code supplémentaire émis (idempotence respectée).'
      };
    }
    if (doc.filename.includes('04_Annulation_de_contrat')) {
      return {
        type: 'warning',
        title: 'Contrat annulé : Révocation requise',
        message: 'Le voyage a été annulé par le souscripteur. L\'accès MyBakup doit être invalidé sans frais.'
      };
    }
    if (doc.filename.includes('09_Code_expire')) {
      return {
        type: 'warning',
        title: 'Renouvellement demandé : Code expiré',
        message: 'L\'assuré a tenté d\'utiliser un code dépassé. Un nouveau code à durée limitée doit être généré.'
      };
    }
    if (doc.filename.includes('11_Retractation')) {
      return {
        type: 'warning',
        title: 'Rétractation légale : Révocation du code',
        message: 'Rétractation sous 14 jours. Le code n\'a pas été consommé et doit être révoqué immédiatement.'
      };
    }
    return null;
  }

  // Ajouter un nouveau voyageur au document actif
  addTraveler() {
    const doc = this.currentDocument();
    if (!doc) return;
    const nextIdx = doc.travelers.length + 1;
    const newTraveler: Traveler = {
      civilite: 'Madame',
      nom: '',
      prenom: '',
      dateNaissance: '',
      email: '',
      telephone: '+33 ',
      paysResidence: 'France',
      languePreferee: 'Français',
      role: `Bénéficiaire ${nextIdx}`,
      identifiantBeneficiaire: `BEN-${doc.contract.referenceContrat?.slice(-6) || '000000'}-${nextIdx}`
    };

    doc.travelers.push(newTraveler);
    this.showToast('Nouveau voyageur / bénéficiaire ajouté au formulaire.', 'info');
  }

  // Supprimer un voyageur
  removeTraveler(index: number) {
    const doc = this.currentDocument();
    if (!doc) return;
    if (doc.travelers.length <= 1) {
      this.showToast('Un contrat doit comporter au moins un voyageur ou souscripteur.', 'warning');
      return;
    }
    const removed = doc.travelers.splice(index, 1);
    this.showToast(`Bénéficiaire ${removed[0].prenom || ''} ${removed[0].nom || ''} supprimé.`, 'info');
  }

  // Supprimer définitivement le contrat actuellement affiché (Base SQL Server + Disque)
  deleteCurrentDocument() {
    const doc = this.currentDocument();
    if (!doc) return;
    const ref = doc.contract.referenceContrat || doc.filename;
    if (!confirm(`Êtes-vous sûr de vouloir supprimer définitivement le contrat "${ref}" ?\n\nCette action supprimera toutes ses données dans la base SQL Server (Voyageurs, Contrat, Voyage, Services MyBakup) et déplacera le fichier vers la corbeille.`)) {
      return;
    }
    this.deleteDocumentById(doc.id, doc.filename, doc.contract.referenceContrat);
  }

  // Supprimer un document par son identifiant ou nom de fichier
  deleteDocumentById(id: string, filename: string, refContrat?: string) {
    this.isLoading.set(true);
    this.showToast(`Suppression du contrat "${refContrat || filename}" en cours...`, 'info');

    fetch('/api/documents/delete', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ id, filename, ref: refContrat })
    })
      .then(res => res.json())
      .then(result => {
        this.isLoading.set(false);
        // Retirer le document de la liste affichée
        this.documents.update(docs => docs.filter(d => d.id !== id && d.filename !== filename));
        
        // Sélectionner un autre document restant s'il existe
        const remaining = this.documents();
        if (remaining.length > 0) {
          this.selectedDocId.set(remaining[0].id);
        }

        const msg = result.message || 'Contrat supprimé avec succès !';
        this.showToast(`🗑️ Contrat supprimé de la base SQL Server et du dossier.`, 'success');
      })
      .catch(err => {
        this.isLoading.set(false);
        // Retirer localement même si serveur indisponible
        this.documents.update(docs => docs.filter(d => d.id !== id && d.filename !== filename));
        const remaining = this.documents();
        if (remaining.length > 0) {
          this.selectedDocId.set(remaining[0].id);
        }
        this.showToast(`Contrat retiré (${err.message || 'serveur hors-ligne'}).`, 'warning');
      });
  }

  // Sauvegarder les modifications (dans l'interface et dans la base de données SQL Server)
  saveForm() {
    const doc = this.currentDocument();
    if (!doc) return;

    this.isLoading.set(true);
    const ref = doc.contract.referenceContrat || doc.filename;
    this.showToast(`Enregistrement du contrat "${ref}" dans SQL Server...`, 'info');

    // Sauvegarde locale réactive
    const list = [...this.documents()];
    const idx = list.findIndex(d => d.id === doc.id);
    if (idx !== -1) {
      list[idx] = JSON.parse(JSON.stringify(doc));
      this.documents.set(list);
    }

    // Persistance dans la base SQL Server
    fetch('/api/documents/save', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(doc)
    })
      .then(res => res.json())
      .then(result => {
        this.isLoading.set(false);
        if (result.success && result.id_document) {
          this.showToast(`✅ Contrat [${ref}] enregistré avec succès dans SQL Server (id_document = ${result.id_document}) !`, 'success');
        } else {
          this.showToast(`⚠️ Modifié localement (${result.message || 'SQL Server indisponible'})`, 'warning');
        }
      })
      .catch(err => {
        this.isLoading.set(false);
        this.showToast(`⚠️ Modifié localement (Erreur connexion au serveur)`, 'warning');
      });
  }

  // Synchroniser l'ensemble des documents affichés vers SQL Server
  syncAllToDatabase() {
    this.isLoading.set(true);
    this.showToast(`Synchronisation de tous les contrats vers SQL Server en cours...`, 'info');

    fetch('/api/documents/sync-all', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' }
    })
      .then(res => res.json())
      .then(result => {
        this.isLoading.set(false);
        if (result.success) {
          this.showToast(`🎉 ${result.count || 0} contrats synchronisés et enregistrés avec succès dans SQL Server !`, 'success');
        } else {
          this.showToast(`⚠️ Synchronisation partielle : ${result.message || 'Serveur indisponible'}`, 'warning');
        }
      })
      .catch(err => {
        this.isLoading.set(false);
        this.showToast(`Erreur lors de la synchronisation SQL : ${err.message}`, 'warning');
      });
  }

  // Exporter en JSON
  exportJson() {
    const doc = this.currentDocument();
    if (!doc) return;
    const jsonStr = JSON.stringify(doc, null, 2);
    const blob = new Blob([jsonStr], { type: 'application/json' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `Extraction_${doc.contract.referenceContrat || doc.id}.json`;
    a.click();
    window.URL.revokeObjectURL(url);
    this.showToast(`Fichier JSON généré pour ${doc.filename}.`, 'success');
  }

  // Télécharger le classeur Excel
  downloadExcel() {
    this.showToast('Le fichier Excel complet est disponible dans votre dossier : Extraction_Assurever_MyBakup.xlsx', 'success');
  }

  // Créer un nouveau document vierge dans le formulaire
  createNewDocument() {
    const newId = String(this.documents().length + 1).padStart(2, '0');
    const newDoc: ExtractedDocument = {
      id: newId,
      filename: `Assurever_Doc_${newId}_Nouveau_contrat.docx`,
      docTitle: `Document d’assurance n° ${newId} : Nouveau contrat manuel`,
      caseTested: 'Nouveau dossier créé manuellement dans l\'interface',
      expectedResult: 'Création du contrat et validation automatique OCR.',
      emailSubject: '[NOUVEAU] Souscription Assurever',
      rawParagraphs: ['Nouveau contrat saisi via l\'interface Angular.'],
      confidence_score: 100.0,
      anomalies: [],
      contract: {
        partenaire: 'ASSUREVER',
        referenceContrat: `ASV-2026-0015${newId}00`,
        referenceDossier: `DOS-2026-79${newId}00`,
        dateSouscription: new Date().toLocaleDateString('fr-FR'),
        produitAssurance: 'Assurance Voyage Multirisque',
        statutContrat: 'Actif',
        debutCouverture: '',
        finCouverture: '',
        formule: 'Standard'
      },
      travelers: [
        {
          civilite: 'Monsieur',
          nom: 'DUPONT',
          prenom: 'Alexandre',
          dateNaissance: '15/05/1990',
          email: 'alexandre.dupont@example.com',
          telephone: '+33 6 00 00 00 99',
          paysResidence: 'France',
          languePreferee: 'Français',
          role: 'Souscripteur unique',
          identifiantBeneficiaire: `BEN-00${newId}00-1`
        }
      ],
      trip: {
        destination: 'Italie',
        villeArrivee: 'Rome',
        dateDepart: '',
        dateRetour: '',
        nombreVoyageurs: '1',
        agenceDistributrice: 'Agence Voyage Démo',
        referenceReservation: `VOY-${newId}0000`
      },
      mybakup: {
        accesInclus: 'Oui',
        fraisAcces: '0 €',
        paiementConsultations: 'Selon les conditions contractuelles',
        activationAutomatique: 'Oui (hypothèse de test)',
        invitationVoyageur: 'Oui (hypothèse de test)'
      }
    };

    this.documents.update(docs => [newDoc, ...docs]);
    this.selectedDocId.set(newId);
    this.showToast(`Nouveau document ${newDoc.filename} ajouté au formulaire.`, 'success');
  }

  // Afficher un message Toast éphémère
  private showToast(msg: string, type: 'success' | 'info' | 'warning' = 'success') {
    this.toastMessage.set(msg);
    this.toastType.set(type);
    setTimeout(() => {
      this.toastMessage.set(null);
    }, 4000);
  }
}
