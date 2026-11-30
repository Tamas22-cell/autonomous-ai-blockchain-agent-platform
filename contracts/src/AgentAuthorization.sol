// SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

contract AgentAuthorization {
    address public immutable owner;

    mapping(address => bool) public authorizedAgents;

    event AgentAuthorized(address indexed agent);
    event AgentRevoked(address indexed agent);

    error Unauthorized();
    error InvalidAddress();

    constructor() {
        owner = msg.sender;
    }

    modifier onlyOwner() {
        if (msg.sender != owner) revert Unauthorized();
        _;
    }

    function authorizeAgent(address agent) external onlyOwner {
        if (agent == address(0)) revert InvalidAddress();
        authorizedAgents[agent] = true;
        emit AgentAuthorized(agent);
    }

    function revokeAgent(address agent) external onlyOwner {
        authorizedAgents[agent] = false;
        emit AgentRevoked(agent);
    }

    function isAuthorized(address agent)
        external view returns (bool)
    {
        return authorizedAgents[agent];
    }
}
