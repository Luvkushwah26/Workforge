<?php
declare(strict_types=1);

/** WorkForge-side integration example. Include from a server-side ClassGuru module. */
final class WorkForgeSupportClient
{
    private string $baseUrl;

    public function __construct(
        string $baseUrl,
        private string $apiKey,
        private string $clientCode,
        bool $allowLocalHttp = false
    ) {
        $parts = parse_url($baseUrl);
        $local = in_array($parts['host'] ?? '', ['localhost', '127.0.0.1', '::1'], true);
        if (!$parts || !isset($parts['host']) || isset($parts['user']) || isset($parts['pass']) ||
            (($parts['scheme'] ?? '') !== 'https' && !($allowLocalHttp && $local && ($parts['scheme'] ?? '') === 'http'))) {
            throw new InvalidArgumentException('Configure an HTTPS WorkForge API URL.');
        }
        if ($apiKey === '' || $clientCode === '' || preg_match('/[\r\n]/', $apiKey)) {
            throw new InvalidArgumentException('Configure the integration key and client code securely.');
        }
        $this->baseUrl = rtrim($baseUrl, '/');
    }

    /** Persist requestId and payload locally before calling; reuse both on retry. */
    public function createTicket(string $requestId, array $fields): array
    {
        if ($requestId === '' || strlen($requestId) > 120) {
            throw new InvalidArgumentException('A stable request ID of 1-120 characters is required.');
        }
        $payload = array_merge($fields, ['request_id' => $requestId, 'external_client_id' => $this->clientCode]);
        return $this->request('POST', '/integrations/classguru/tickets', $payload);
    }

    public function ticket(int $ticketId): array
    {
        return $this->request('GET', '/integrations/classguru/tickets/' . $this->positiveId($ticketId));
    }

    public function messages(int $ticketId, int $offset = 0): array
    {
        return $this->request('GET', '/integrations/classguru/tickets/' . $this->positiveId($ticketId) . '/messages?limit=25&offset=' . max(0, $offset));
    }

    /** Replies are not idempotent; do not blindly retry after an uncertain response. */
    public function reply(int $ticketId, string $content): array
    {
        return $this->request('POST', '/integrations/classguru/tickets/' . $this->positiveId($ticketId) . '/messages', ['content' => $content]);
    }

    private function positiveId(int $id): int
    {
        if ($id < 1) {
            throw new InvalidArgumentException('A positive ticket ID is required.');
        }
        return $id;
    }

    private function request(string $method, string $path, ?array $payload = null): array
    {
        $curl = curl_init($this->baseUrl . $path);
        $headers = ['Authorization: Bearer ' . $this->apiKey, 'Accept: application/json'];
        $options = [CURLOPT_RETURNTRANSFER => true, CURLOPT_CUSTOMREQUEST => $method,
            CURLOPT_CONNECTTIMEOUT => 10, CURLOPT_TIMEOUT => 30, CURLOPT_FOLLOWLOCATION => false,
            CURLOPT_SSL_VERIFYPEER => true, CURLOPT_SSL_VERIFYHOST => 2];
        if ($payload !== null) {
            $headers[] = 'Content-Type: application/json';
            $options[CURLOPT_POSTFIELDS] = json_encode($payload, JSON_THROW_ON_ERROR);
        }
        $options[CURLOPT_HTTPHEADER] = $headers;
        curl_setopt_array($curl, $options);
        $body = curl_exec($curl);
        $status = (int) curl_getinfo($curl, CURLINFO_HTTP_CODE);
        unset($curl); // PHP 8+ CurlHandle releases resources when it leaves scope.
        if ($body === false) {
            throw new RuntimeException('WorkForge request failed. Retry ticket creation with the same request ID.');
        }
        if ($status < 200 || $status >= 300) {
            // Avoid logging keys, headers, request bodies or copied client content.
            throw new RuntimeException('WorkForge returned HTTP ' . $status . '. Consult the integration error table.');
        }
        return json_decode($body, true, 512, JSON_THROW_ON_ERROR);
    }
}

// Explicit CLI demo; including this file never submits a ticket.
if (PHP_SAPI === 'cli' && realpath($_SERVER['SCRIPT_FILENAME'] ?? '') === __FILE__) {
    if (empty($argv[1])) {
        fwrite(STDERR, "Supply a previously persisted request ID as the first argument.\n");
        exit(2);
    }
    $client = new WorkForgeSupportClient(
        getenv('WORKFORGE_API_URL') ?: '',
        getenv('WORKFORGE_INTEGRATION_KEY') ?: '',
        getenv('WORKFORGE_CLIENT_CODE') ?: ''
    );
    $ticket = $client->createTicket($argv[1], [
        'subject' => 'Example support request',
        'description' => 'Synthetic integration validation. No production data.',
        'category' => 'General', 'priority' => 'normal'
    ]);
    echo 'Ticket: ' . $ticket['number'] . PHP_EOL;
}
