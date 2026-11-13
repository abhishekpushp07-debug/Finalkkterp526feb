// Excel/PDF libraries (~700KB) load only when the user actually exports, never with the page.
import { toast } from 'sonner';

const failed = error => {
  toast.error('Export could not load. Check your internet and try again.');
  throw error;
};

export const loadXlsx = () => import('xlsx').catch(failed);

export const loadPdf = () => Promise.all([import('jspdf'), import('jspdf-autotable')])
  .then(([pdf, table]) => ({ jsPDF: pdf.default, autoTable: table.default }))
  .catch(failed);
