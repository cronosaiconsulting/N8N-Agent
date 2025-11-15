/**
 * Main page for n8n AI Workflow Builder
 */
import { useState, useEffect } from 'react';
import Head from 'next/head';
import WorkflowForm from '@/components/WorkflowForm';
import WorkflowStatus from '@/components/WorkflowStatus';
import { apiClient, WorkflowGenerateResponse } from '@/lib/api';

export default function Home() {
  const [currentWorkflow, setCurrentWorkflow] = useState<WorkflowGenerateResponse | null>(null);
  const [isGenerating, setIsGenerating] = useState(false);

  const handleGenerate = async (prompt: string, recipeType?: string) => {
    setIsGenerating(true);
    try {
      const response = await apiClient.generateWorkflow({
        prompt,
        recipe_type: recipeType,
      });
      setCurrentWorkflow(response);
    } catch (error: any) {
      console.error('Failed to generate workflow:', error);
      alert('Failed to generate workflow: ' + (error.response?.data?.detail || error.message));
    } finally {
      setIsGenerating(false);
    }
  };

  const handleReset = () => {
    setCurrentWorkflow(null);
  };

  return (
    <>
      <Head>
        <title>n8n AI Workflow Builder</title>
        <meta name="description" content="Generate n8n workflows from natural language" />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <link rel="icon" href="/favicon.ico" />
      </Head>

      <main className="min-h-screen py-12 px-4 sm:px-6 lg:px-8">
        <div className="max-w-6xl mx-auto">
          {/* Header */}
          <div className="text-center mb-12">
            <h1 className="text-4xl font-bold text-gray-900 mb-4">
              n8n AI Workflow Builder
            </h1>
            <p className="text-lg text-gray-600">
              Describe your automation in natural language, and we'll generate an n8n workflow for you
            </p>
          </div>

          {/* Main Content */}
          {!currentWorkflow ? (
            <WorkflowForm onGenerate={handleGenerate} isGenerating={isGenerating} />
          ) : (
            <WorkflowStatus workflowId={currentWorkflow.workflow_id} onReset={handleReset} />
          )}

          {/* Footer */}
          <div className="mt-12 text-center text-sm text-gray-500">
            <p>Powered by Kimi K2 Thinking + LangChain</p>
          </div>
        </div>
      </main>
    </>
  );
}
