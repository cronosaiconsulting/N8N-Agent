/**
 * Component to display workflow generation status
 */
import { useState, useEffect } from 'react';
import { apiClient, WorkflowStatusResponse } from '@/lib/api';

interface WorkflowStatusProps {
  workflowId: number;
  onReset: () => void;
}

const STATUS_MESSAGES: { [key: string]: string } = {
  intent_parsed: 'Parsing your request...',
  plan_created: 'Creating workflow plan...',
  awaiting_confirmation: 'Awaiting your confirmation',
  skeleton_generated: 'Generating workflow structure...',
  parameters_filled: 'Filling in details...',
  validation_failed: 'Validating workflow...',
  validated: 'Workflow validated successfully',
  staged_in_n8n: 'Workflow created in n8n',
  active_in_n8n: 'Workflow is active',
  failed: 'Generation failed',
};

export default function WorkflowStatus({ workflowId, onReset }: WorkflowStatusProps) {
  const [status, setStatus] = useState<WorkflowStatusResponse | null>(null);
  const [isPolling, setIsPolling] = useState(true);
  const [isActivating, setIsActivating] = useState(false);

  useEffect(() => {
    const fetchStatus = async () => {
      try {
        const data = await apiClient.getWorkflowStatus(workflowId);
        setStatus(data);

        // Stop polling if workflow is in final state
        if (['staged_in_n8n', 'active_in_n8n', 'failed'].includes(data.status)) {
          setIsPolling(false);
        }
      } catch (error) {
        console.error('Failed to fetch status:', error);
      }
    };

    fetchStatus();

    if (isPolling) {
      const interval = setInterval(fetchStatus, 2000);
      return () => clearInterval(interval);
    }
  }, [workflowId, isPolling]);

  const handleConfirm = async (confirmed: boolean) => {
    try {
      await apiClient.confirmWorkflow({
        workflow_id: workflowId,
        confirmed,
      });
      setIsPolling(true);
    } catch (error: any) {
      alert('Failed to confirm: ' + (error.response?.data?.detail || error.message));
    }
  };

  const handleActivate = async () => {
    setIsActivating(true);
    try {
      await apiClient.activateWorkflow(workflowId);
      setIsPolling(true);
    } catch (error: any) {
      alert('Failed to activate: ' + (error.response?.data?.detail || error.message));
    } finally {
      setIsActivating(false);
    }
  };

  if (!status) {
    return (
      <div className="card max-w-3xl mx-auto text-center">
        <div className="animate-pulse">
          <div className="h-4 bg-gray-200 rounded w-3/4 mx-auto mb-4"></div>
          <div className="h-4 bg-gray-200 rounded w-1/2 mx-auto"></div>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Status Card */}
      <div className="card">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-2xl font-bold text-gray-900">Workflow Generation</h2>
          <button onClick={onReset} className="btn-secondary text-sm">
            Start New
          </button>
        </div>

        {/* Status */}
        <div className="mb-6">
          <div className="flex items-center space-x-3">
            {isPolling && (
              <svg className="animate-spin h-5 w-5 text-blue-600" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
              </svg>
            )}
            <span className="text-lg font-medium text-gray-700">
              {STATUS_MESSAGES[status.status] || status.status}
            </span>
          </div>
        </div>

        {/* Human Readable Plan */}
        {status.human_readable_plan && (
          <div className="mb-6 p-4 bg-blue-50 rounded-lg">
            <h3 className="font-medium text-gray-900 mb-2">Workflow Plan:</h3>
            <p className="text-gray-700 whitespace-pre-wrap">{status.human_readable_plan}</p>
          </div>
        )}

        {/* Confirmation Buttons */}
        {status.status === 'awaiting_confirmation' && (
          <div className="flex space-x-4">
            <button onClick={() => handleConfirm(true)} className="btn-primary flex-1">
              Confirm & Build
            </button>
            <button onClick={() => handleConfirm(false)} className="btn-secondary flex-1">
              Cancel
            </button>
          </div>
        )}

        {/* n8n Link */}
        {status.n8n_workflow_id && (
          <div className="mt-6 p-4 bg-green-50 rounded-lg">
            <h3 className="font-medium text-gray-900 mb-2">Workflow Created!</h3>
            <p className="text-gray-700 mb-4">
              Your workflow has been created in n8n with ID: <code className="bg-gray-200 px-2 py-1 rounded">{status.n8n_workflow_id}</code>
            </p>

            {status.status === 'staged_in_n8n' && (
              <button
                onClick={handleActivate}
                disabled={isActivating}
                className="btn-primary"
              >
                {isActivating ? 'Activating...' : 'Activate Workflow'}
              </button>
            )}

            {status.status === 'active_in_n8n' && (
              <p className="text-green-600 font-medium">✓ Workflow is now active!</p>
            )}
          </div>
        )}

        {/* Error Message */}
        {status.error_message && (
          <div className="mt-6 p-4 bg-red-50 rounded-lg">
            <h3 className="font-medium text-red-900 mb-2">Error:</h3>
            <p className="text-red-700">{status.error_message}</p>
          </div>
        )}

        {/* Workflow JSON */}
        {status.final_workflow_json && (
          <div className="mt-6">
            <details className="cursor-pointer">
              <summary className="font-medium text-gray-900 mb-2">
                View Generated Workflow JSON
              </summary>
              <pre className="mt-2 p-4 bg-gray-100 rounded-lg text-sm overflow-auto max-h-96">
                {JSON.stringify(status.final_workflow_json, null, 2)}
              </pre>
            </details>
          </div>
        )}
      </div>
    </div>
  );
}
