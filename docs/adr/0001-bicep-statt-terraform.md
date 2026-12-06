# ADR 0001: Bicep statt Terraform für Infrastructure as Code

- Status: akzeptiert
- Datum: 2026-12-06

## Kontext

Die Infrastruktur von ai_docs soll als Code beschrieben und reproduzierbar bereitgestellt werden. Zielplattform ist ausschließlich Azure, eine Multi-Cloud-Strategie ist nicht geplant. Der Betriebsaufwand für die IaC-Werkzeuge soll möglichst gering bleiben.

## Optionen

1. **Terraform:** Sehr verbreitet und Multi-Cloud-fähig. Benötigt aber ein State-File inklusive sicherem Speicherort (z. B. Storage Account) und Locking. Neue Azure-Features sind im Provider teilweise erst Wochen nach dem Release verfügbar.
2. **Bicep:** Azure-nativ, kein eigenes State-File, weil der Ist-Zustand direkt bei Azure abgefragt wird. Neue Azure-Features sind sofort nutzbar. Funktioniert ausschließlich mit Azure.

## Entscheidung

Wir nehmen Bicep, weil wir nur Azure nutzen und so den Aufwand für State-Verwaltung und Locking vollständig einsparen. Zusätzlich haben wir ohne Verzögerung Zugriff auf neue Azure-Features. Die Multi-Cloud-Fähigkeit von Terraform bringt uns keinen Vorteil.

## Konsequenzen

Leichter: kein State-Backend einzurichten und abzusichern, keine State-Konflikte, schnellere Nutzung neuer Azure-Dienste.
Schwerer: Terraform ist am Markt verbreiteter, Bicep-Erfahrung ist seltener und weniger übertragbar.
Bei einer Revision (z. B. Multi-Cloud-Strategie) müssten die Bicep-Templates nach Terraform migriert und bestehende Ressourcen per `terraform import` in einen neuen State übernommen werden.