// SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

import "../src/AgentAuthorization.sol";

contract AgentAuthorizationTest {
    AgentAuthorization auth;
    address agent = address(0x1234);

    function setUp() public {
        auth = new AgentAuthorization();
    }

    function testOwner() public view {
        require(auth.owner() == address(this));
    }

    function testAuthorizeAgent() public {
        auth.authorizeAgent(agent);
        require(auth.isAuthorized(agent));
    }

    function testRevokeAgent() public {
        auth.authorizeAgent(agent);
        auth.revokeAgent(agent);
        require(!auth.isAuthorized(agent));
    }

    function testDefaultUnauthorized() public view {
        require(!auth.isAuthorized(agent));
    }

    function testRejectZeroAddress() public {
        try auth.authorizeAgent(address(0)) {
            revert("Zero address accepted");
        } catch {}
    }

    function testUnauthorizedCaller() public {
        ExternalCaller caller = new ExternalCaller();

        try caller.authorize(auth, agent) {
            revert("Unauthorized caller accepted");
        } catch {}

        require(!auth.isAuthorized(agent));
    }
}

contract ExternalCaller {
    function authorize(
        AgentAuthorization auth,
        address agent
    ) external {
        auth.authorizeAgent(agent);
    }
}
