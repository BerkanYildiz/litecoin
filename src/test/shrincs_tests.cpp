// Copyright (c) 2026 The Litecoin Core developers
// Distributed under the MIT software license, see the accompanying
// file COPYING or http://www.opensource.org/licenses/mit-license.php.

#include <crypto/shrincs.h>
#include <test/data/shrincs.h>
#include <util/strencodings.h>

#include <boost/test/unit_test.hpp>

#include <array>
#include <vector>

BOOST_AUTO_TEST_SUITE(shrincs_tests)

BOOST_AUTO_TEST_CASE(reference_signatures)
{
    for (const char* encoded : {shrincs_vectors::STATEFUL, shrincs_vectors::STATEFUL_DEPTH_9, shrincs_vectors::STATELESS}) {
        auto pk{ParseHex(shrincs_vectors::PUBLIC_KEY)};
        auto message{ParseHex(shrincs_vectors::MESSAGE)};
        auto signature{ParseHex(encoded)};
        BOOST_REQUIRE(shrincs::Verify(pk, signature, message));

        // The seed and both roots bind each of the two signature modes.
        for (size_t pos : {0, 16, 32}) {
            pk[pos] ^= 1;
            BOOST_CHECK(!shrincs::Verify(pk, signature, message));
            pk[pos] ^= 1;
        }
        message.back() ^= 1;
        BOOST_CHECK(!shrincs::Verify(pk, signature, message));
        message.back() ^= 1;

        for (size_t pos : std::array<size_t, 6>{0, 1, 17, 19, signature.size() / 2, signature.size() - 1}) {
            signature[pos] ^= 1;
            BOOST_CHECK(!shrincs::Verify(pk, signature, message));
            signature[pos] ^= 1;
        }
        BOOST_CHECK(!shrincs::Verify(pk, Span{signature}.first(signature.size() - 1), message));
        signature.push_back(0);
        BOOST_CHECK(!shrincs::Verify(pk, signature, message));
    }
}

BOOST_AUTO_TEST_CASE(reject_malformed_encodings)
{
    const auto pk{ParseHex(shrincs_vectors::PUBLIC_KEY)};
    const auto message{ParseHex(shrincs_vectors::MESSAGE)};
    auto signature{ParseHex(shrincs_vectors::STATEFUL_DEPTH_9)};
    BOOST_REQUIRE_EQUAL(signature.size(), 677U);
    BOOST_CHECK(!shrincs::Verify({}, signature, message));
    BOOST_CHECK(!shrincs::Verify(Span{pk}.first(47), signature, message));
    BOOST_CHECK(!shrincs::Verify(pk, {}, message));
    BOOST_CHECK(!shrincs::Verify(pk, signature, {}));
    BOOST_CHECK(!shrincs::Verify(pk, signature, Span{message}.first(31)));

    signature[17] = 2; // The index must fit in nine bits.
    BOOST_CHECK(!shrincs::Verify(pk, signature, message));
    signature[0] = 255; // Stateless mode requires its own fixed length.
    BOOST_CHECK(!shrincs::Verify(pk, signature, message));
}

BOOST_AUTO_TEST_SUITE_END()
