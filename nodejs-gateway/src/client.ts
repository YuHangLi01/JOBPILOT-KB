/**
 * PythonAgentClient — thin HTTP wrapper around the Python Agent REST API.
 *
 * All methods return the parsed JSON body or throw on non-2xx responses.
 * The client reads PYTHON_AGENT_URL from the environment (default: http://localhost:8000).
 */

import axios, { AxiosInstance, AxiosError } from 'axios';
import { pythonAgentUrl } from './middleware/feature-flag';

export interface HealthResponse {
  status: 'ok' | 'error';
  version?: string;
}

export interface RoutingRequest {
  jd_text: string;
  resume_text?: string;
}

export interface RoutingResponse {
  job_type: string;
  sub_type: string;
  level: string;
  locale: string;
  channel: string;
  expected_skills: string[];
  forbidden_skills: string[];
  confidence: number;
}

export interface JdLabelRequest {
  jd_text: string;
}

export interface JdLabelResponse {
  job_type: string;
  sub_type: string;
  level: string;
  locale: string;
  channel: string;
  reasoning: string;
  confidence: number;
}

export interface ResumeAnalyzeRequest {
  resume_text: string;
}

export interface ResumeAnalyzeResponse {
  skills: string[];
  experience_years: number;
  education_level: string;
  language: string;
}

export class PythonAgentClient {
  private readonly http: AxiosInstance;

  constructor(baseUrl?: string) {
    this.http = axios.create({
      baseURL: baseUrl ?? pythonAgentUrl(),
      timeout: 30_000,
      headers: { 'Content-Type': 'application/json' },
    });
  }

  async health(): Promise<HealthResponse> {
    const { data } = await this.http.get<HealthResponse>('/health');
    return data;
  }

  async labelJd(req: JdLabelRequest): Promise<JdLabelResponse> {
    const { data } = await this.http.post<JdLabelResponse>('/jd/label', req);
    return data;
  }

  async analyzeResume(req: ResumeAnalyzeRequest): Promise<ResumeAnalyzeResponse> {
    const { data } = await this.http.post<ResumeAnalyzeResponse>('/resume/analyze', req);
    return data;
  }

  async routing(req: RoutingRequest): Promise<RoutingResponse> {
    const { data } = await this.http.post<RoutingResponse>('/routing/decide', req);
    return data;
  }
}

export function createClient(baseUrl?: string): PythonAgentClient {
  return new PythonAgentClient(baseUrl);
}
