import { ApiError } from "./api";

const uploadErrors: Record<number, string> = {
  413: "Die Datei ist größer als 10 MB.",
  415: "Nur PDF-Dateien werden akzeptiert.",
  422: "Das PDF enthält keinen auslesbaren Text (z. B. ein Scan) oder ist beschädigt.",
  429: "Upload-Limit der Demo erreicht. Bitte später erneut versuchen.",
};

const chatErrors: Record<number, string> = {
  429: "Fragen-Limit der Demo erreicht. Bitte später erneut versuchen.",
};

function describe(error: unknown, table: Record<number, string>): string {
  if (error instanceof ApiError && table[error.status]) return table[error.status];
  return "Etwas ist schiefgelaufen. Bitte erneut versuchen.";
}

export const describeUploadError = (error: unknown) => describe(error, uploadErrors);
export const describeChatError = (error: unknown) => describe(error, chatErrors);
