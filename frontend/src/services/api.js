/* Satu modul untuk seluruh panggilan API, dikelompokkan per resource sesuai
   backend/educast-openapi.yaml. Set VITE_USE_MOCK=true untuk menjalankan FE tanpa backend. */
import { api, toError } from '../lib/apiClient.js';

export const USE_MOCK = import.meta.env.VITE_USE_MOCK === 'true';

const get = async (url, config) => { try { return (await api.get(url, config)).data; } catch (e) { throw toError(e); } };
const post = async (url, body, config) => { try { return (await api.post(url, body, config)).data; } catch (e) { throw toError(e); } };
const del = async (url, config) => { try { return (await api.delete(url, config)).data; } catch (e) { throw toError(e); } };

export const authApi = {
  login: (role, email, password) => post('/auth/login', { role, email, password }),
  register: body => post('/auth/register', body),
  logout: () => post('/auth/logout'),
  me: () => get('/auth/me'),
};

export const metaApi = {
  dataFormat: () => get('/meta/data-format'),
  provinces: () => get('/meta/provinces'),
  provincesGeojson: () => get('/meta/provinces/geojson'),
};

export const schoolsApi = {
  list: params => get('/schools', { params }),
  get: id => get(`/schools/${id}`),
  history: id => get(`/schools/${id}/history`),
  me: () => get('/schools/me'),
  dashboard: () => get('/schools/me/dashboard'),
};

export const recordsApi = {
  list: params => get('/schools/me/records', { params }),
  summary: () => get('/schools/me/records/summary'),
  get: id => get(`/schools/me/records/${id}`),
  domain: (domain, params) => get(`/schools/me/records/domains/${domain}`, { params }),
  deleteAll: () => del('/schools/me/records', { params: { confirm: true } }),
};

export const uploadsApi = {
  validate: (mode, { file, csvText, sourceName }) => {
    if (file) {
      const form = new FormData();
      form.append('mode', mode);
      form.append('file', file);
      return post('/schools/me/uploads/validate', form, { headers: { 'Content-Type': 'multipart/form-data' } });
    }
    return post('/schools/me/uploads/validate', { mode, csv_text: csvText, source_name: sourceName });
  },
  commit: uploadId => post(`/schools/me/uploads/${uploadId}/commit`),
  cancel: uploadId => del(`/schools/me/uploads/${uploadId}`),
  list: params => get('/schools/me/uploads', { params }),
};

export const modelsApi = {
  list: () => get('/models'),
  get: id => get(`/models/${id}`),
};

export const forecastApi = {
  runSchool: modelId => post('/schools/me/forecasts', { model_id: modelId }),
  listSchool: params => get('/schools/me/forecasts', { params }),
  runKemen: body => post('/forecasts', body),
  listKemen: params => get('/forecasts', { params }),
  get: runId => get(`/forecasts/${runId}`),
  remove: runId => del(`/forecasts/${runId}`),
  result: (runId, resultId) => get(`/forecasts/${runId}/results/${resultId}`),
  shap: (runId, resultId, top) => get(`/forecasts/${runId}/results/${resultId}/shap`, { params: top ? { top } : undefined }),
  recommendations: (runId, resultId) => get(`/forecasts/${runId}/results/${resultId}/recommendations`),
  simulationOptions: (runId, resultId) => get(`/forecasts/${runId}/results/${resultId}/simulation-options`),
  simulate: (runId, resultId, overrides) => post(`/forecasts/${runId}/results/${resultId}/simulate`, { overrides }),
  summary: runId => get(`/forecasts/${runId}/summary`),
  previewTrend: (scope, schoolIds) => get('/forecasts/preview-trend', { params: { scope, school_ids: schoolIds } }),
};

export const analyticsApi = {
  overview: (target, year) => get('/analytics/overview', { params: { target, year } }),
  distribution: (target, year, provinceId) => get('/analytics/distribution', { params: { target, year, province_id: provinceId } }),
  provinces: (target, year, limit) => get('/analytics/provinces', { params: { target, year, limit } }),
  province: (id, target, year) => get(`/analytics/provinces/${id}`, { params: { target, year } }),
  recommendations: params => get('/analytics/recommendations', { params }),
};
