import { ApiError } from "./api";

const uploadErrors: Record<number, string> = {
  413: "Die Datei ist größer als 10 MB.",
  415: "Nur PDF-Dateien werden akzeptiert.",
  422: "Das PDF enthält keinen auslesbaren Text (z. B. ein Scan) oder ist beschädigt.",
  429: "Zu viele Uploads. Bitte später erneut versuchen.",
};

const chatErrors: Record<number, string> = {
  429: "Zu viele Fragen in kurzer Zeit. Bitte kurz warten.",
};

function describe(error: unknown, table: Record<number, string>): string {
  if (error instanceof ApiError && table[error.status]) return table[error.status];
  return "Etwas ist schiefgelaufen. Bitte erneut versuchen.";
}

export const describeUploadError = (error: unknown) => describe(error, uploadErrors);
export const describeChatError = (error: unknown) => describe(error, chatErrors);
