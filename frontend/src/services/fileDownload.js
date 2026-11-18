import api from './managedAxios';

// Reads the backend's error text even when the response was requested as a file (blob).
export async function errorMessage(error, fallback = 'Something went wrong. Please try again.') {
  const data = error?.response?.data;
  try {
    if (data instanceof Blob) {
      const parsed = JSON.parse(await data.text());
      return parsed.detail || fallback;
    }
  } catch { return fallback; }
  return (typeof data?.detail === 'string' && data.detail) || fallback;
}

// Downloads a server-made file (PDF / Excel) using the file name the server sends.
export async function downloadFile(url, params, fallbackName) {
  const response = await api.get(url, { params, responseType: 'blob', timeout: 300000 });
  const header = response.headers?.['content-disposition'] || '';
  const name = (header.match(/filename="?([^";]+)"?/) || [])[1] || fallbackName;
  const href = URL.createObjectURL(response.data);
  const link = document.createElement('a');
  link.href = href;
  link.download = name;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(href), 1500);
  return name;
}
